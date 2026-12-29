"""Extract images and charts with surrounding text context from DOCX, PDF, PPTX, XLSX, and folders.

Produces a structured `media_manifest.json` so upstream AI agents can cross-verify
their own multimodal inspection against deterministic extraction: filenames, headings,
slide/sheet names, captions, surrounding text, aspect ratios, structured chart data,
and optional OCR snippets.
"""

from __future__ import annotations

import hashlib
import io
import json
import posixpath
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops

from .ooxml_charts import (
    col_letters_to_index,
    parse_ooxml_chart_xml,
    render_chart_preview,
    resolve_excel_formula,
)

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
_CAPTION_RE = re.compile(
    r"^\s*(?:Fig(?:ure)?\.?\s*(\d+(?:[.\-]\d+)?)|图\s*(\d+(?:[.\-]\d+)?))(?:\s*[:：.\-—\s]|$)",
    re.IGNORECASE,
)
_PROSE_FIG_REF_RE = re.compile(
    r"^\s*(?:图\s*\d+\s*(?:中|所示|给出|显示|总结|展示|和图|与图|为|是|的)|"
    r"Fig(?:ure)?\.?\s*\d+\s+(?:shows|depicts|illustrates|presents|compares|demonstrates|lists|summarizes|gives|displays)\b)",
    re.IGNORECASE,
)
_HEADING_PREFIX_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*|[一二三四五六七八九十]+)[、.\s]+\S")
_SUBCAPTION_RE = re.compile(r"^\s*\([a-zA-Z0-9]\)\s*\S")
_ALGO_OR_TABLE_RE = re.compile(r"^\s*(?:Algorithm\s*\d+|Table\s*\d+|算法\s*\d+|表\s*\d+)", re.IGNORECASE)
_NOISE_CAPTION_PHRASES = ("点击图片可查看", "click to view", "查看大图")

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_V_NS = "urn:schemas-microsoft-com:vml"
_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
_P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
_X_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_XDR_NS = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
_C_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"


@dataclass
class MediaAsset:
    """Structured metadata for one extracted image/figure/chart asset."""

    id: str
    path: str
    source_file: str
    source_type: str  # "docx" | "pdf_figure" | "pdf_raster" | "pptx_image" | "pptx_chart" | "xlsx_image" | "xlsx_chart" | "image"
    original_name: str
    width_px: int
    height_px: int
    aspect_ratio: float
    orientation: str  # "landscape" | "portrait" | "square"
    recommended_slot: str  # "wide_panel" | "tall_panel" | "gallery_tile"
    page: int | None = None
    section_heading: str = ""
    caption: str = ""
    context_before: str = ""
    context_after: str = ""
    ocr_text: str = ""
    chart_data: dict[str, Any] | None = None


def _nfkc(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def _parse_caption_num(text: str) -> tuple[str, str] | None:
    """Return `(lang_tag, figure_num)` if `text` is a real figure caption (not prose reference)."""
    norm = " ".join(_nfkc(text).split())
    if not norm or len(norm) > 220:
        return None
    if _PROSE_FIG_REF_RE.match(norm):
        return None
    m = _CAPTION_RE.match(norm)
    if not m:
        return None
    if m.group(1):
        return ("en", m.group(1))
    return ("zh", m.group(2))


def _classify_geometry(w: int, h: int) -> tuple[float, str, str]:
    ratio = round(w / max(h, 1), 2)
    if ratio >= 1.28:
        return ratio, "landscape", "wide_panel"
    if ratio <= 0.80:
        return ratio, "portrait", "tall_panel"
    return ratio, "square", "gallery_tile"


def _trim_white_borders(im: Image.Image, pad: int = 10) -> Image.Image:
    """Trim uniform white margins around rendered PDF figure crops."""
    rgb = im.convert("RGB")
    bg = Image.new("RGB", rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg)
    # Ignore near-white compression/anti-aliasing speckles (threshold > 12)
    gray = diff.convert("L").point(lambda v: 255 if v > 12 else 0)
    bbox = gray.getbbox()
    if not bbox:
        return rgb
    x0 = max(0, bbox[0] - pad)
    y0 = max(0, bbox[1] - pad)
    x1 = min(rgb.width, bbox[2] + pad)
    y1 = min(rgb.height, bbox[3] + pad)
    return rgb.crop((x0, y0, x1, y1))


def _safe_stem(name: str) -> str:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", name).strip("_")
    return cleaned[:48] or "doc"


def _run_ocr_if_available(img_path: Path, ocr_engine: Any, max_dim: int = 1280) -> str:
    """Run RapidOCR on a downscaled in-memory copy so 4K screenshots complete quickly."""
    if ocr_engine is None:
        return ""
    try:
        with Image.open(img_path) as im:
            rgb = im.convert("RGB")
            if max(rgb.size) > max_dim:
                rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            rgb.save(buf, format="PNG")
            img_bytes = buf.getvalue()
        res, _ = ocr_engine(img_bytes)
        if not res:
            return ""
        texts = [str(item[1]).strip() for item in res if len(item) >= 2 and str(item[1]).strip()]
        return " | ".join(texts)[:280]
    except Exception:
        return ""


def _init_ocr(enable_ocr: bool) -> Any:
    if not enable_ocr:
        return None
    try:
        from rapidocr_onnxruntime import RapidOCR

        return RapidOCR()
    except Exception:
        return None


def extract_docx_media(
    docx_path: Path,
    out_dir: Path,
    *,
    min_px: int = 80,
    ocr_engine: Any = None,
) -> list[MediaAsset]:
    """Extract embedded images and surrounding heading/caption context from a `.docx` file."""
    assets: list[MediaAsset] = []
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _safe_stem(docx_path.stem)

    with zipfile.ZipFile(docx_path, "r") as zf:
        names = set(zf.namelist())
        if "word/document.xml" not in names:
            return assets

        # 1. Build relationship map rId -> target path inside zip
        rel_map: dict[str, str] = {}
        rels_file = "word/_rels/document.xml.rels"
        if rels_file in names:
            rel_root = ET.fromstring(zf.read(rels_file))
            for rel in rel_root.findall(f"{{{_REL_NS}}}Relationship"):
                rid = rel.attrib.get("Id", "")
                target = rel.attrib.get("Target", "")
                if rid and target:
                    norm = target.lstrip("/")
                    if not norm.startswith("word/"):
                        norm = f"word/{norm}"
                    rel_map[rid] = norm

        # 2. Walk paragraphs in document reading order (including inside tables)
        doc_root = ET.fromstring(zf.read("word/document.xml"))
        events: list[dict[str, Any]] = []
        current_heading = ""

        for p_el in doc_root.iter(f"{{{_W_NS}}}p"):
            txt = "".join(t.text or "" for t in p_el.iter(f"{{{_W_NS}}}t")).strip()
            pstyle = ""
            ppr = p_el.find(f"{{{_W_NS}}}pPr")
            if ppr is not None:
                ps = ppr.find(f"{{{_W_NS}}}pStyle")
                if ps is not None:
                    pstyle = ps.attrib.get(f"{{{_W_NS}}}val", "")

            rids: list[str] = []
            for blip in p_el.iter(f"{{{_A_NS}}}blip"):
                rid = blip.attrib.get(f"{{{_R_NS}}}embed")
                if rid:
                    rids.append(rid)
            for imdata in p_el.iter(f"{{{_V_NS}}}imagedata"):
                rid = imdata.attrib.get(f"{{{_R_NS}}}id")
                if rid:
                    rids.append(rid)

            is_heading = bool(txt) and (
                any(k in pstyle.lower() for k in ("heading", "title", "标题"))
                or (len(txt) <= 40 and bool(_HEADING_PREFIX_RE.match(txt)) and not rids)
            )
            if is_heading:
                current_heading = txt
            if txt:
                events.append(
                    {"kind": "text", "text": txt, "heading": current_heading, "is_heading": is_heading}
                )
            for rid in rids:
                events.append({"kind": "image", "rid": rid, "heading": current_heading})

        # 3. Extract referenced images with before/after context (avoiding next-section headings as captions)
        seen_hashes: set[str] = set()
        img_counter = 0
        for idx, ev in enumerate(events):
            if ev["kind"] != "image":
                continue
            target = rel_map.get(ev["rid"], "")
            if not target or target not in names:
                continue
            raw_bytes = zf.read(target)
            digest = hashlib.md5(raw_bytes).hexdigest()
            if digest in seen_hashes:
                continue

            try:
                with Image.open(io.BytesIO(raw_bytes)) as im:
                    w, h = im.size
                    if w < min_px or h < min_px:
                        continue
                    img_counter += 1
                    seen_hashes.add(digest)
                    orig_name = Path(target).name
                    out_ext = ".jpg" if Path(target).suffix.lower() in (".jpg", ".jpeg") else ".png"
                    out_file = out_dir / f"{stem}_docx_{img_counter:02d}{out_ext}"
                    if out_ext == ".jpg":
                        im.convert("RGB").save(out_file, format="JPEG", quality=92)
                    else:
                        im.convert("RGBA").save(out_file, format="PNG")
            except Exception:
                continue

            before_events: list[dict[str, Any]] = []
            for j in range(idx - 1, max(-1, idx - 6), -1):
                if events[j]["kind"] == "text":
                    before_events.append(events[j])
                    if len(before_events) >= 2:
                        break
            before_events.reverse()

            after_events: list[dict[str, Any]] = []
            for j in range(idx + 1, min(len(events), idx + 5)):
                if events[j]["kind"] == "text":
                    after_events.append(events[j])
                    if len(after_events) >= 2:
                        break

            def _is_usable_caption(e: dict[str, Any]) -> bool:
                t = e["text"]
                if e.get("is_heading"):
                    return False
                if any(p in t.lower() for p in _NOISE_CAPTION_PHRASES):
                    return False
                return True

            caption = ""
            # Priority 1: immediate non-heading paragraph AFTER image that looks like a real caption
            if after_events and _is_usable_caption(after_events[0]):
                cand = after_events[0]["text"]
                if _parse_caption_num(cand) or (8 <= len(cand) <= 80 and not cand.endswith(("：", ":"))):
                    caption = cand
            # Priority 2: immediate non-heading short label BEFORE image (e.g. "场景截图：关闭VP环境")
            if not caption and before_events and _is_usable_caption(before_events[-1]):
                cand = before_events[-1]["text"]
                if len(cand) <= 80:
                    caption = cand
            # Priority 3: fall back to section heading if no explicit caption exists
            if not caption and ev["heading"]:
                caption = ev["heading"]

            ratio, orient, rec_slot = _classify_geometry(w, h)
            ocr_txt = _run_ocr_if_available(out_file, ocr_engine)
            assets.append(
                MediaAsset(
                    id=f"{stem}_docx_{img_counter:02d}",
                    path=str(out_file.resolve()),
                    source_file=docx_path.name,
                    source_type="docx",
                    original_name=orig_name,
                    width_px=w,
                    height_px=h,
                    aspect_ratio=ratio,
                    orientation=orient,
                    recommended_slot=rec_slot,
                    section_heading=ev["heading"],
                    caption=caption[:160],
                    context_before=" ".join(e["text"] for e in before_events)[:240],
                    context_after=" ".join(e["text"] for e in after_events)[:240],
                    ocr_text=ocr_txt,
                )
            )
    return assets


def _is_prose_block(
    btxt: str,
    bx0: float,
    by0: float,
    bx1: float,
    by1: float,
    col_w: float,
) -> bool:
    """Classify whether a PDF text block above a figure is body prose rather than a diagram label."""
    norm = " ".join(_nfkc(btxt).split())
    if not norm:
        return False
    if _SUBCAPTION_RE.match(norm) and len(norm) <= 45:
        return False
    if _parse_caption_num(norm) is not None:
        return True
    if _ALGO_OR_TABLE_RE.match(norm):
        return True
    bw = bx1 - bx0
    bh = by1 - by0
    lines = [ln.strip() for ln in btxt.splitlines() if ln.strip()]
    if len(norm) >= 55:
        return True
    # Only treat as multi-line prose when vertically taller than one horizontal axis-label row
    if len(lines) >= 2 and bh >= 16.0 and bw >= col_w * 0.50:
        return True
    if re.search(r"\[\d+(?:[,\-]\d+)*\]", norm):
        return True
    # Short trailing paragraph line ending in sentence punctuation
    if bw >= col_w * 0.30 and norm[-1] in "。！？；：.,;:" and len(norm) >= 6:
        return True
    if len(norm) >= 4 and norm.endswith(("所示。", "所示：", "所示:", "如下：", "如下:", "组成：", "组成:")):
        return True
    return False


def _merge_bilingual_captions(text_blocks: list[tuple]) -> list[dict[str, Any]]:
    """Extract unique caption anchors, merging stacked Chinese+English pairs (`图N` + `Fig.N`)."""
    import fitz

    raw_caps: list[dict[str, Any]] = []
    for b in text_blocks:
        btxt = " ".join(str(b[4]).split())
        parsed = _parse_caption_num(btxt)
        if parsed is None:
            continue
        lang, fnum = parsed
        raw_caps.append(
            {
                "lang": lang,
                "num": fnum,
                "text": btxt,
                "rect": fitz.Rect(b[0], b[1], b[2], b[3]),
            }
        )

    raw_caps.sort(key=lambda c: (c["rect"].y0, c["rect"].x0))
    merged: list[dict[str, Any]] = []
    used: set[int] = set()
    for i, ci in enumerate(raw_caps):
        if i in used:
            continue
        used.add(i)
        combined = dict(ci)
        for j in range(i + 1, len(raw_caps)):
            if j in used:
                continue
            cj = raw_caps[j]
            if cj["num"] != ci["num"] or cj["lang"] == ci["lang"]:
                continue
            dy = cj["rect"].y0 - ci["rect"].y1
            cx_diff = abs(
                (ci["rect"].x0 + ci["rect"].x1) / 2.0 - (cj["rect"].x0 + cj["rect"].x1) / 2.0
            )
            if -6.0 <= dy <= 24.0 and cx_diff < 120.0:
                used.add(j)
                combined["text"] = f"{ci['text']} | {cj['text']}"
                combined["rect"] = fitz.Rect(
                    min(ci["rect"].x0, cj["rect"].x0),
                    min(ci["rect"].y0, cj["rect"].y0),
                    max(ci["rect"].x1, cj["rect"].x1),
                    max(ci["rect"].y1, cj["rect"].y1),
                )
                break
        merged.append(combined)
    return merged


def _cluster_rects_upward(rects: list[Any], anchor_y: float, max_gap: float = 38.0) -> list[Any]:
    """Keep only the contiguous vertical cluster of visual rects directly above `anchor_y`."""
    if not rects:
        return []
    ordered = sorted(rects, key=lambda r: r.y1, reverse=True)
    # Seed with the element closest to anchor_y (must sit reasonably close to the caption)
    if anchor_y - ordered[0].y1 > 85.0:
        return []
    cluster = [ordered[0]]
    cur_top = ordered[0].y0
    changed = True
    remaining = ordered[1:]
    while changed:
        changed = False
        next_rem = []
        for r in remaining:
            if r.y1 >= cur_top - max_gap:
                cluster.append(r)
                cur_top = min(cur_top, r.y0)
                changed = True
            else:
                next_rem.append(r)
        remaining = next_rem
    return cluster


def _find_pdf_figure_rect(page: Any, cap_rect: Any, text_blocks: list[tuple]) -> Any:
    """Estimate the tight bounding box of a PDF figure sitting immediately above its caption."""
    import fitz

    pw, ph = page.rect.width, page.rect.height
    cap_cx = (cap_rect.x0 + cap_rect.x1) / 2.0

    # Strict column classification using caption center & edges
    if cap_cx < pw * 0.44 and cap_rect.x1 < pw * 0.54:
        col_x0, col_x1 = 0.0, pw * 0.505
    elif cap_cx > pw * 0.56 and cap_rect.x0 > pw * 0.46:
        col_x0, col_x1 = pw * 0.495, pw
    else:
        col_x0, col_x1 = 0.0, pw
    col_w = col_x1 - col_x0

    # 1. Nearest prose/heading/table/prev-caption boundary above the caption in this column
    prose_bottom = 36.0
    for b in text_blocks:
        bx0, by0, bx1, by1, btxt = b[0], b[1], b[2], b[3], str(b[4]).strip()
        if by1 >= cap_rect.y0 - 2.0:
            continue
        if bx1 < col_x0 + 8.0 or bx0 > col_x1 - 8.0:
            continue
        if _is_prose_block(btxt, bx0, by0, bx1, by1, col_w):
            prose_bottom = max(prose_bottom, by1 + 2.0)

    # 2. Candidate embedded raster images strictly inside column & above caption
    # (allow slight bottom whitespace overlap with cap_rect.y0 as long as image center is above caption)
    raster_rects: list[Any] = []
    for info in page.get_image_info():
        bbox = info.get("bbox")
        if not bbox:
            continue
        r = fitz.Rect(bbox)
        if r.width < 25 or r.height < 20:
            continue
        if r.x0 < col_x0 - 12.0 or r.x1 > col_x1 + 12.0:
            continue
        if r.y0 < prose_bottom - 12.0:
            continue
        if (r.y0 + r.y1) / 2.0 < cap_rect.y0 and r.y1 <= cap_rect.y1 + 8.0:
            raster_rects.append(r)

    clustered_rasters = _cluster_rects_upward(raster_rects, cap_rect.y0, max_gap=42.0)
    if clustered_rasters:
        union = fitz.Rect(clustered_rasters[0])
        for r in clustered_rasters[1:]:
            union.include_rect(r)
        # Include short sub-captions `(a) ...` sitting between subplots and main caption
        for b in text_blocks:
            bx0, by0, bx1, by1, btxt = b[0], b[1], b[2], b[3], " ".join(str(b[4]).split())
            if not btxt or len(btxt) > 50 or not _SUBCAPTION_RE.match(_nfkc(btxt)):
                continue
            br = fitz.Rect(bx0, by0, bx1, by1)
            if br.x0 >= union.x0 - 30 and br.x1 <= union.x1 + 30 and br.y0 >= union.y0 and br.y1 <= cap_rect.y0 - 1:
                union.include_rect(br)
        pad = 3.0
        final_rect = fitz.Rect(
            max(col_x0, union.x0 - pad),
            max(0.0, union.y0 - pad),
            min(col_x1, union.x1 + pad),
            min(cap_rect.y0 - 1.5, union.y1 + pad),
        )
        if final_rect.width >= 55 and final_rect.height >= 40:
            return final_rect

    # 3. Pure vector figures (drawings strictly inside column, clustered upward from caption)
    drawing_rects: list[Any] = []
    for d in page.get_drawings():
        r = d.get("rect")
        if r is None or r.is_empty or (r.width < 1.5 and r.height < 1.5):
            continue
        # Strictly inside the caption's column so cross-column rules never bridge columns
        if r.x0 < col_x0 - 6.0 or r.x1 > col_x1 + 6.0:
            continue
        if r.y0 < prose_bottom - 4.0 or r.y1 > cap_rect.y0 + 3.0:
            continue
        # Skip page-wide header/footer frames and full-column horizontal divider lines
        if r.width > pw * 0.90 and r.height > ph * 0.80:
            continue
        if r.height < 1.8 and r.width > col_w * 0.82:
            continue
        drawing_rects.append(r)

    clustered_drawings = _cluster_rects_upward(drawing_rects, cap_rect.y0, max_gap=32.0)
    if not clustered_drawings:
        return None

    union = fitz.Rect(clustered_drawings[0])
    for r in clustered_drawings[1:]:
        union.include_rect(r)

    # Include short diagram/axis text labels strictly below prose_bottom and adjacent to drawings
    expanded = fitz.Rect(
        max(col_x0, union.x0 - 22.0),
        max(prose_bottom, union.y0 - 10.0),
        min(col_x1, union.x1 + 22.0),
        min(cap_rect.y0 - 1.5, union.y1 + 14.0),
    )
    for b in text_blocks:
        bx0, by0, bx1, by1, btxt = b[0], b[1], b[2], b[3], str(b[4]).strip()
        if not btxt or _is_prose_block(btxt, bx0, by0, bx1, by1, col_w):
            continue
        br = fitz.Rect(bx0, by0, bx1, by1)
        if br.y0 >= prose_bottom and br.y1 <= cap_rect.y0 - 1.0 and expanded.intersects(br):
            union.include_rect(br)

    pad = 6.0
    final_rect = fitz.Rect(
        max(col_x0, union.x0 - pad),
        max(prose_bottom, union.y0 - pad),
        min(col_x1, union.x1 + pad),
        min(cap_rect.y0 - 1.5, union.y1 + pad),
    )
    if final_rect.width < 55 or final_rect.height < 40:
        return None
    return final_rect


def extract_pdf_media(
    pdf_path: Path,
    out_dir: Path,
    *,
    dpi: int = 220,
    min_px: int = 100,
    ocr_engine: Any = None,
) -> list[MediaAsset]:
    """Extract vector/composite figures (via caption anchors) and embedded rasters from a PDF."""
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF (`pymupdf`) is required for PDF media extraction.") from exc

    assets: list[MediaAsset] = []
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _safe_stem(pdf_path.stem)

    doc = fitz.open(str(pdf_path))
    fig_counter = 0
    seen_raster_xrefs: set[int] = set()
    total_pages = len(doc)

    try:
        for pno in range(total_pages):
            page = doc[pno]
            ph = page.rect.height
            text_blocks = [b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()]
            page_full_text = " ".join(str(b[4]) for b in text_blocks)
            is_author_bio_page = (pno >= total_pages - 2) and any(
                k in page_full_text
                for k in ("作者简介", "Biography", "BIOGRAPHY", "硕士研究生", "硕士生", "出生于", "博士生导师", "主要研究")
            )
            cropped_rects: list[Any] = []

            # Tier A: Caption-anchored figure cropping (captures vector charts, TikZ, matplotlib & raster figures)
            for cap in _merge_bilingual_captions(text_blocks):
                fig_rect = _find_pdf_figure_rect(page, cap["rect"], text_blocks)
                if fig_rect is None:
                    continue
                pix = page.get_pixmap(clip=fig_rect, dpi=dpi, alpha=False)
                im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                im = _trim_white_borders(im, pad=10)
                if im.width < min_px or im.height < min_px:
                    continue

                fig_counter += 1
                cropped_rects.append(fig_rect)
                out_file = out_dir / f"{stem}_p{pno + 1:02d}_fig{fig_counter:02d}.png"
                im.save(out_file, format="PNG")
                ratio, orient, rec_slot = _classify_geometry(im.width, im.height)
                ocr_txt = _run_ocr_if_available(out_file, ocr_engine)
                assets.append(
                    MediaAsset(
                        id=f"{stem}_p{pno + 1:02d}_fig{fig_counter:02d}",
                        path=str(out_file.resolve()),
                        source_file=pdf_path.name,
                        source_type="pdf_figure",
                        original_name=out_file.name,
                        width_px=im.width,
                        height_px=im.height,
                        aspect_ratio=ratio,
                        orientation=orient,
                        recommended_slot=rec_slot,
                        page=pno + 1,
                        caption=cap["text"][:220],
                        context_after=cap["text"][:220],
                        ocr_text=ocr_txt,
                    )
                )

            # Tier B: Fallback embedded raster images not already covered by Tier A crops
            for info in page.get_image_info(xrefs=True):
                xref = int(info.get("xref", 0))
                if xref <= 0 or xref in seen_raster_xrefs:
                    continue
                bbox = info.get("bbox")
                if bbox:
                    r = fitz.Rect(bbox)
                    if any(cr.intersects(r) for cr in cropped_rects):
                        seen_raster_xrefs.add(xref)
                        continue
                    # Skip journal masthead logos at very top of page 1
                    if pno == 0 and r.y1 < ph * 0.14 and (r.width / max(r.height, 1)) > 2.6:
                        seen_raster_xrefs.add(xref)
                        continue
                    # Skip author headshot portraits on biography pages
                    if is_author_bio_page and 0.62 <= (r.width / max(r.height, 1)) <= 0.90 and r.width < 110:
                        seen_raster_xrefs.add(xref)
                        continue
                try:
                    raw = doc.extract_image(xref)
                    img_bytes = raw["image"]
                    with Image.open(io.BytesIO(img_bytes)) as im:
                        if im.width < max(min_px, 140) or im.height < max(min_px, 120):
                            continue
                        seen_raster_xrefs.add(xref)
                        fig_counter += 1
                        out_file = out_dir / f"{stem}_p{pno + 1:02d}_img{fig_counter:02d}.png"
                        im.convert("RGB").save(out_file, format="PNG")
                        w, h = im.size
                except Exception:
                    continue
                ratio, orient, rec_slot = _classify_geometry(w, h)
                ocr_txt = _run_ocr_if_available(out_file, ocr_engine)
                page_snippet = " ".join(str(b[4]).strip() for b in text_blocks[:2])[:220]
                assets.append(
                    MediaAsset(
                        id=f"{stem}_p{pno + 1:02d}_img{fig_counter:02d}",
                        path=str(out_file.resolve()),
                        source_file=pdf_path.name,
                        source_type="pdf_raster",
                        original_name=out_file.name,
                        width_px=w,
                        height_px=h,
                        aspect_ratio=ratio,
                        orientation=orient,
                        recommended_slot=rec_slot,
                        page=pno + 1,
                        context_before=page_snippet,
                        ocr_text=ocr_txt,
                    )
                )
    finally:
        doc.close()

    return assets


def _resolve_zip_rel(base_part: str, target: str) -> str:
    """Resolve a relative OOXML relationship target against its source part path."""
    if target.startswith("/"):
        return target.lstrip("/")
    base_dir = posixpath.dirname(base_part)
    return posixpath.normpath(posixpath.join(base_dir, target))


def _load_rels_map(zf: zipfile.ZipFile, part_path: str) -> dict[str, tuple[str, str]]:
    """Load `{rId: (resolved_target, rel_type)}` for an OOXML part."""
    part_dir = posixpath.dirname(part_path)
    part_name = posixpath.basename(part_path)
    rels_path = posixpath.join(part_dir, "_rels", f"{part_name}.rels") if part_dir else f"_rels/{part_name}.rels"
    if rels_path not in set(zf.namelist()):
        return {}
    out: dict[str, tuple[str, str]] = {}
    root = ET.fromstring(zf.read(rels_path))
    for rel in root.findall(f"{{{_REL_NS}}}Relationship"):
        rid = rel.attrib.get("Id", "")
        target = rel.attrib.get("Target", "")
        rtype = rel.attrib.get("Type", "")
        if rid and target and not rel.attrib.get("TargetMode", "").lower() == "external":
            out[rid] = (_resolve_zip_rel(part_path, target), rtype)
    return out


def extract_pptx_media(
    pptx_path: Path,
    out_dir: Path,
    *,
    min_px: int = 80,
    ocr_engine: Any = None,
) -> list[MediaAsset]:
    """Extract embedded images and native DrawingML charts (with `chart_data`) from a `.pptx` file."""
    assets: list[MediaAsset] = []
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _safe_stem(pptx_path.stem)

    with zipfile.ZipFile(pptx_path, "r") as zf:
        names = set(zf.namelist())
        if "ppt/presentation.xml" not in names:
            return assets

        # 1. Resolve slide parts in exact presentation order
        pres_rels = _load_rels_map(zf, "ppt/presentation.xml")
        pres_root = ET.fromstring(zf.read("ppt/presentation.xml"))
        slide_parts: list[str] = []
        for sld_id in pres_root.iter(f"{{{_P_NS}}}sldId"):
            rid = sld_id.attrib.get(f"{{{_R_NS}}}id", "")
            if rid in pres_rels and pres_rels[rid][0] in names:
                slide_parts.append(pres_rels[rid][0])
        if not slide_parts:
            slide_parts = sorted(
                (n for n in names if re.match(r"^ppt/slides/slide\d+\.xml$", n)),
                key=lambda s: int(re.search(r"(\d+)", s).group(1)),  # type: ignore[union-attr]
            )

        # 2. Detect repeated template/watermark images across >=3 slides & >=50% of deck
        hash_slide_counts: Counter[str] = Counter()
        slide_meta: list[dict[str, Any]] = []
        for slide_no, spart in enumerate(slide_parts, 1):
            sroot = ET.fromstring(zf.read(spart))
            srels = _load_rels_map(zf, spart)

            # Extract slide title and body text
            title_txt = ""
            body_texts: list[str] = []
            for sp in sroot.iter(f"{{{_P_NS}}}sp"):
                txt = " ".join(t.text.strip() for t in sp.iter(f"{{{_A_NS}}}t") if t.text and t.text.strip())
                if not txt:
                    continue
                ph = sp.find(f".//{{{_P_NS}}}ph")
                ph_type = ph.attrib.get("type", "") if ph is not None else ""
                if not title_txt and ph_type in ("title", "ctrTitle", "subTitle"):
                    title_txt = txt
                else:
                    body_texts.append(txt)
            if not title_txt and body_texts:
                title_txt = body_texts[0][:90]

            img_rids: list[str] = []
            for blip in sroot.iter(f"{{{_A_NS}}}blip"):
                rid = blip.attrib.get(f"{{{_R_NS}}}embed")
                if rid and rid in srels:
                    img_rids.append(rid)

            chart_rids: list[str] = []
            for ch in sroot.iter(f"{{{_C_NS}}}chart"):
                rid = ch.attrib.get(f"{{{_R_NS}}}id")
                if rid and rid in srels:
                    chart_rids.append(rid)

            slide_hashes: set[str] = set()
            for rid in img_rids:
                tgt = srels[rid][0]
                if tgt in names:
                    slide_hashes.add(hashlib.md5(zf.read(tgt)).hexdigest())
            for h in slide_hashes:
                hash_slide_counts[h] += 1

            slide_meta.append(
                {
                    "slide_no": slide_no,
                    "title": title_txt,
                    "body": " ".join(body_texts)[:240],
                    "srels": srels,
                    "img_rids": img_rids,
                    "chart_rids": chart_rids,
                }
            )

        total_slides = max(1, len(slide_meta))
        template_hashes = {
            h for h, cnt in hash_slide_counts.items() if cnt >= 3 and (cnt / total_slides) >= 0.5
        }

        # 3. Emit images & charts per slide
        seen_hashes: set[str] = set()
        img_counter = 0
        chart_counter = 0
        for sm in slide_meta:
            slide_no = sm["slide_no"]
            srels = sm["srels"]
            for rid in sm["img_rids"]:
                tgt = srels[rid][0]
                if tgt not in names:
                    continue
                raw_bytes = zf.read(tgt)
                digest = hashlib.md5(raw_bytes).hexdigest()
                if digest in template_hashes or digest in seen_hashes:
                    continue
                try:
                    with Image.open(io.BytesIO(raw_bytes)) as im:
                        w, h = im.size
                        if w < min_px or h < min_px:
                            continue
                        seen_hashes.add(digest)
                        img_counter += 1
                        out_ext = ".jpg" if Path(tgt).suffix.lower() in (".jpg", ".jpeg") else ".png"
                        out_file = out_dir / f"{stem}_s{slide_no:02d}_img{img_counter:02d}{out_ext}"
                        if out_ext == ".jpg":
                            im.convert("RGB").save(out_file, format="JPEG", quality=92)
                        else:
                            im.convert("RGBA").save(out_file, format="PNG")
                except Exception:
                    continue
                ratio, orient, rec_slot = _classify_geometry(w, h)
                ocr_txt = _run_ocr_if_available(out_file, ocr_engine)
                assets.append(
                    MediaAsset(
                        id=f"{stem}_s{slide_no:02d}_img{img_counter:02d}",
                        path=str(out_file.resolve()),
                        source_file=pptx_path.name,
                        source_type="pptx_image",
                        original_name=Path(tgt).name,
                        width_px=w,
                        height_px=h,
                        aspect_ratio=ratio,
                        orientation=orient,
                        recommended_slot=rec_slot,
                        page=slide_no,
                        section_heading=sm["title"][:120],
                        caption=sm["title"][:160],
                        context_before=sm["body"],
                        ocr_text=ocr_txt,
                    )
                )

            for rid in sm["chart_rids"]:
                tgt = srels[rid][0]
                if tgt not in names:
                    continue
                try:
                    cdata = parse_ooxml_chart_xml(zf.read(tgt))
                except Exception:
                    continue
                if not cdata.get("series"):
                    continue
                chart_counter += 1
                out_file = out_dir / f"{stem}_s{slide_no:02d}_chart{chart_counter:02d}.png"
                if not render_chart_preview(cdata, out_file):
                    continue
                with Image.open(out_file) as im:
                    w, h = im.size
                ratio, orient, rec_slot = _classify_geometry(w, h)
                cap = cdata.get("title") or sm["title"] or f"Slide {slide_no} Chart {chart_counter}"
                assets.append(
                    MediaAsset(
                        id=f"{stem}_s{slide_no:02d}_chart{chart_counter:02d}",
                        path=str(out_file.resolve()),
                        source_file=pptx_path.name,
                        source_type="pptx_chart",
                        original_name=Path(tgt).name,
                        width_px=w,
                        height_px=h,
                        aspect_ratio=ratio,
                        orientation=orient,
                        recommended_slot=rec_slot,
                        page=slide_no,
                        section_heading=sm["title"][:120],
                        caption=str(cap)[:160],
                        context_before=sm["body"],
                        chart_data=cdata,
                    )
                )

    return assets


def _parse_xlsx_shared_strings(zf: zipfile.ZipFile, names: set[str]) -> list[str]:
    if "xl/sharedStrings.xml" not in names:
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    out: list[str] = []
    for si in root.findall(f"{{{_X_NS}}}si"):
        txt = "".join(t.text or "" for t in si.iter(f"{{{_X_NS}}}t"))
        out.append(txt.strip())
    return out


def _parse_xlsx_sheet_cells(
    xml_bytes: bytes, shared_strings: list[str]
) -> tuple[dict[tuple[int, int], str], str]:
    """Extract cell text lookup `(col, row) -> str` and a concise header/summary snippet."""
    root = ET.fromstring(xml_bytes)
    cells: dict[tuple[int, int], str] = {}
    preview_tokens: list[str] = []
    ref_re = re.compile(r"^([A-Z]+)(\d+)$", re.IGNORECASE)

    for c_el in root.iter(f"{{{_X_NS}}}c"):
        ref = c_el.attrib.get("r", "")
        m = ref_re.match(ref)
        if not m:
            continue
        col_i = col_letters_to_index(m.group(1))
        row_i = int(m.group(2))
        ctype = c_el.attrib.get("t", "")
        val = ""
        if ctype == "s":
            v_el = c_el.find(f"{{{_X_NS}}}v")
            if v_el is not None and v_el.text and v_el.text.isdigit():
                idx = int(v_el.text)
                if 0 <= idx < len(shared_strings):
                    val = shared_strings[idx]
        elif ctype == "inlineStr":
            val = "".join(t.text or "" for t in c_el.iter(f"{{{_X_NS}}}t")).strip()
        else:
            v_el = c_el.find(f"{{{_X_NS}}}v")
            if v_el is not None and v_el.text is not None:
                val = v_el.text.strip()
        if val:
            cells[(col_i, row_i)] = val
            if row_i <= 6 and len(preview_tokens) < 24:
                preview_tokens.append(val)

    return cells, " | ".join(preview_tokens)[:240]


def extract_xlsx_media(
    xlsx_path: Path,
    out_dir: Path,
    *,
    min_px: int = 80,
    ocr_engine: Any = None,
) -> list[MediaAsset]:
    """Extract embedded images and native Excel charts (with `chart_data`) from an `.xlsx` workbook."""
    assets: list[MediaAsset] = []
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _safe_stem(xlsx_path.stem)

    with zipfile.ZipFile(xlsx_path, "r") as zf:
        names = set(zf.namelist())
        if "xl/workbook.xml" not in names:
            return assets

        shared_strings = _parse_xlsx_shared_strings(zf, names)
        wb_rels = _load_rels_map(zf, "xl/workbook.xml")
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))

        # 1. Load all worksheets in workbook order + build cross-sheet cell lookup for chart formulas
        sheet_entries: list[tuple[int, str, str]] = []
        for idx, sh in enumerate(wb_root.iter(f"{{{_X_NS}}}sheet"), 1):
            sname = sh.attrib.get("name", f"Sheet{idx}")
            rid = sh.attrib.get(f"{{{_R_NS}}}id", "")
            if rid in wb_rels and wb_rels[rid][0] in names:
                sheet_entries.append((idx, sname, wb_rels[rid][0]))

        sheets_cells: dict[str, dict[tuple[int, int], str]] = {}
        sheet_summaries: dict[str, str] = {}
        for _, sname, spart in sheet_entries:
            cells, summary = _parse_xlsx_sheet_cells(zf.read(spart), shared_strings)
            sheets_cells[sname] = cells
            sheet_summaries[sname] = summary

        def _resolver(formula: str) -> list[str]:
            return resolve_excel_formula(formula, sheets_cells)

        # 2. Walk each sheet's drawings to extract anchored images and native charts
        seen_hashes: set[str] = set()
        img_counter = 0
        chart_counter = 0

        for sheet_idx, sname, spart in sheet_entries:
            srels = _load_rels_map(zf, spart)
            drawing_parts = [
                tgt
                for tgt, rtype in srels.values()
                if tgt in names and ("drawing" in rtype.lower() or "xl/drawings/" in tgt)
            ]
            sheet_ctx = sheet_summaries.get(sname, "")

            for dpart in drawing_parts:
                drels = _load_rels_map(zf, dpart)
                droot = ET.fromstring(zf.read(dpart))

                # Extract embedded raster images in drawing order
                for blip in droot.iter(f"{{{_A_NS}}}blip"):
                    rid = blip.attrib.get(f"{{{_R_NS}}}embed", "")
                    if rid not in drels:
                        continue
                    tgt = drels[rid][0]
                    if tgt not in names:
                        continue
                    raw_bytes = zf.read(tgt)
                    digest = hashlib.md5(raw_bytes).hexdigest()
                    if digest in seen_hashes:
                        continue
                    try:
                        with Image.open(io.BytesIO(raw_bytes)) as im:
                            w, h = im.size
                            if w < min_px or h < min_px:
                                continue
                            seen_hashes.add(digest)
                            img_counter += 1
                            out_ext = ".jpg" if Path(tgt).suffix.lower() in (".jpg", ".jpeg") else ".png"
                            out_file = out_dir / f"{stem}_sh{sheet_idx:02d}_img{img_counter:02d}{out_ext}"
                            if out_ext == ".jpg":
                                im.convert("RGB").save(out_file, format="JPEG", quality=92)
                            else:
                                im.convert("RGBA").save(out_file, format="PNG")
                    except Exception:
                        continue
                    ratio, orient, rec_slot = _classify_geometry(w, h)
                    ocr_txt = _run_ocr_if_available(out_file, ocr_engine)
                    assets.append(
                        MediaAsset(
                            id=f"{stem}_sh{sheet_idx:02d}_img{img_counter:02d}",
                            path=str(out_file.resolve()),
                            source_file=xlsx_path.name,
                            source_type="xlsx_image",
                            original_name=Path(tgt).name,
                            width_px=w,
                            height_px=h,
                            aspect_ratio=ratio,
                            orientation=orient,
                            recommended_slot=rec_slot,
                            page=sheet_idx,
                            section_heading=sname,
                            caption=sname,
                            context_before=sheet_ctx,
                            ocr_text=ocr_txt,
                        )
                    )

                # Extract native Excel charts
                for ch in droot.iter(f"{{{_C_NS}}}chart"):
                    rid = ch.attrib.get(f"{{{_R_NS}}}id", "")
                    if rid not in drels:
                        continue
                    tgt = drels[rid][0]
                    if tgt not in names:
                        continue
                    try:
                        cdata = parse_ooxml_chart_xml(zf.read(tgt), formula_resolver=_resolver)
                    except Exception:
                        continue
                    if not cdata.get("series"):
                        continue
                    chart_counter += 1
                    out_file = out_dir / f"{stem}_sh{sheet_idx:02d}_chart{chart_counter:02d}.png"
                    if not render_chart_preview(cdata, out_file):
                        continue
                    with Image.open(out_file) as im:
                        w, h = im.size
                    ratio, orient, rec_slot = _classify_geometry(w, h)
                    cap = cdata.get("title") or f"{sname} 图表 {chart_counter}"
                    assets.append(
                        MediaAsset(
                            id=f"{stem}_sh{sheet_idx:02d}_chart{chart_counter:02d}",
                            path=str(out_file.resolve()),
                            source_file=xlsx_path.name,
                            source_type="xlsx_chart",
                            original_name=Path(tgt).name,
                            width_px=w,
                            height_px=h,
                            aspect_ratio=ratio,
                            orientation=orient,
                            recommended_slot=rec_slot,
                            page=sheet_idx,
                            section_heading=sname,
                            caption=str(cap)[:160],
                            context_before=sheet_ctx,
                            chart_data=cdata,
                        )
                    )

    return assets


def extract_media_from_path(
    input_path: str | Path,
    out_dir: str | Path,
    *,
    min_px: int = 80,
    dpi: int = 220,
    enable_ocr: bool = False,
) -> dict[str, Any]:
    """Scan a file or directory (DOCX / PDF / PPTX / XLSX / images) and write `media_manifest.json`."""
    src = Path(input_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    ocr_engine = _init_ocr(enable_ocr)

    files: list[Path] = []
    if src.is_file():
        files = [src]
    elif src.is_dir():
        files = sorted(p for p in src.rglob("*") if p.is_file() and not p.name.startswith("~$"))
    else:
        raise FileNotFoundError(f"Input path does not exist: {src}")

    all_assets: list[MediaAsset] = []
    for f in files:
        ext = f.suffix.lower()
        if ext == ".docx":
            all_assets.extend(extract_docx_media(f, out, min_px=min_px, ocr_engine=ocr_engine))
        elif ext == ".pdf":
            all_assets.extend(extract_pdf_media(f, out, dpi=dpi, min_px=min_px, ocr_engine=ocr_engine))
        elif ext == ".pptx":
            all_assets.extend(extract_pptx_media(f, out, min_px=min_px, ocr_engine=ocr_engine))
        elif ext == ".xlsx":
            all_assets.extend(extract_xlsx_media(f, out, min_px=min_px, ocr_engine=ocr_engine))
        elif ext in _IMAGE_EXTS:
            try:
                with Image.open(f) as im:
                    w, h = im.size
                if w < min_px or h < min_px:
                    continue
                ratio, orient, rec_slot = _classify_geometry(w, h)
                ocr_txt = _run_ocr_if_available(f, ocr_engine)
                all_assets.append(
                    MediaAsset(
                        id=_safe_stem(f.stem),
                        path=str(f.resolve()),
                        source_file=f.name,
                        source_type="image",
                        original_name=f.name,
                        width_px=w,
                        height_px=h,
                        aspect_ratio=ratio,
                        orientation=orient,
                        recommended_slot=rec_slot,
                        section_heading=f.parent.name,
                        caption=f.stem,
                        ocr_text=ocr_txt,
                    )
                )
            except Exception:
                continue

    manifest = {
        "input": str(src.resolve()),
        "out_dir": str(out.resolve()),
        "count": len(all_assets),
        "ocr_enabled": bool(ocr_engine is not None),
        "assets": [asdict(a) for a in all_assets],
    }
    manifest_path = out / "media_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest
