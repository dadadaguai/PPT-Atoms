"""Extract images and figures with surrounding text context from DOCX, PDF, and image folders.

Produces a structured `media_manifest.json` so upstream AI agents can correlate filenames,
section headings, captions, surrounding paragraphs, aspect ratios, and optional OCR text
before visually inspecting images and placing them into media-capable PPT-Atoms layouts.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
_CAPTION_RE = re.compile(
    r"^\s*(?:Fig(?:ure)?\.?\s*\d+(?:[.\-]\d+)?|图\s*\d+(?:[.\-]\d+)?)\s*[:：.\-—\s]",
    re.IGNORECASE,
)
_HEADING_PREFIX_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*|[一二三四五六七八九十]+)[、.\s]+\S")

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_V_NS = "urn:schemas-microsoft-com:vml"
_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


@dataclass
class MediaAsset:
    """Structured metadata for one extracted image/figure asset."""

    id: str
    path: str
    source_file: str
    source_type: str  # "docx" | "pdf_figure" | "pdf_raster" | "image"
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


def _classify_geometry(w: int, h: int) -> tuple[float, str, str]:
    ratio = round(w / max(h, 1), 2)
    if ratio >= 1.28:
        return ratio, "landscape", "wide_panel"
    if ratio <= 0.80:
        return ratio, "portrait", "tall_panel"
    return ratio, "square", "gallery_tile"


def _trim_white_borders(im: Image.Image, pad: int = 12) -> Image.Image:
    """Trim uniform white margins around rendered PDF figure crops."""
    rgb = im.convert("RGB")
    bg = Image.new("RGB", rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg)
    bbox = diff.getbbox()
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


def _run_ocr_if_available(img_path: Path, ocr_engine: Any) -> str:
    if ocr_engine is None:
        return ""
    try:
        res, _ = ocr_engine(str(img_path))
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
                events.append({"kind": "text", "text": txt, "heading": current_heading})
            for rid in rids:
                events.append({"kind": "image", "rid": rid, "heading": current_heading})

        # 3. Extract referenced images with before/after context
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

            before_texts: list[str] = []
            for j in range(idx - 1, max(-1, idx - 6), -1):
                if events[j]["kind"] == "text":
                    before_texts.append(events[j]["text"])
                    if len(before_texts) >= 2:
                        break
            before_texts.reverse()

            after_texts: list[str] = []
            for j in range(idx + 1, min(len(events), idx + 5)):
                if events[j]["kind"] == "text":
                    after_texts.append(events[j]["text"])
                    if len(after_texts) >= 2:
                        break

            caption = ""
            if after_texts and (len(after_texts[0]) <= 80 or _CAPTION_RE.match(after_texts[0])):
                caption = after_texts[0]
            elif before_texts and len(before_texts[-1]) <= 60:
                caption = before_texts[-1]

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
                    context_before=" ".join(before_texts)[:240],
                    context_after=" ".join(after_texts)[:240],
                    ocr_text=ocr_txt,
                )
            )
    return assets


def _find_pdf_figure_rect(page: Any, cap_rect: Any, text_blocks: list[tuple]) -> Any:
    """Estimate the bounding box of a PDF figure sitting immediately above its caption."""
    import fitz

    pw, ph = page.rect.width, page.rect.height
    cap_w = cap_rect.width
    is_two_col = cap_w < pw * 0.56
    if is_two_col:
        # Restrict horizontally to the caption's column
        col_x0 = 0.0 if cap_rect.x0 < pw * 0.45 else pw * 0.48
        col_x1 = pw * 0.52 if cap_rect.x0 < pw * 0.45 else pw
    else:
        col_x0, col_x1 = 0.0, pw

    # Find nearest substantial prose block ABOVE the caption inside the same column(s)
    # (ignoring short diagram labels embedded inside the figure itself)
    prose_bottom = 28.0
    for b in text_blocks:
        bx0, by0, bx1, by1, btxt = b[0], b[1], b[2], b[3], str(b[4]).strip()
        if by1 >= cap_rect.y0 - 4:
            continue
        if bx1 < col_x0 + 8 or bx0 > col_x1 - 8:
            continue
        lines = [ln.strip() for ln in btxt.splitlines() if ln.strip()]
        is_prose = len(btxt) >= 110 or (len(lines) >= 3 and (bx1 - bx0) >= (col_x1 - col_x0) * 0.65)
        is_prev_caption = bool(_CAPTION_RE.match(btxt))
        if is_prose or is_prev_caption:
            prose_bottom = max(prose_bottom, by1 + 4.0)

    # Collect visual primitives (drawings + raster images) between prose_bottom and cap_rect.y0
    visual_rects: list[Any] = []
    for d in page.get_drawings():
        r = d.get("rect")
        if r is None or r.is_empty or r.width < 2 and r.height < 2:
            continue
        if r.y1 <= cap_rect.y0 + 2 and r.y0 >= prose_bottom - 6:
            if r.x1 >= col_x0 and r.x0 <= col_x1:
                # Skip full-page borders or hairline header rules
                if r.width > pw * 0.94 and r.height > ph * 0.85:
                    continue
                visual_rects.append(r)

    for info in page.get_image_info():
        bbox = info.get("bbox")
        if not bbox:
            continue
        r = fitz.Rect(bbox)
        if r.y1 <= cap_rect.y0 + 2 and r.y0 >= prose_bottom - 6:
            if r.x1 >= col_x0 and r.x0 <= col_x1:
                visual_rects.append(r)

    if not visual_rects:
        return None

    union = fitz.Rect(visual_rects[0])
    for r in visual_rects[1:]:
        union.include_rect(r)

    # Include short diagram text labels that fall inside or just around the visual union
    expanded = fitz.Rect(
        max(col_x0, union.x0 - 24),
        max(prose_bottom, union.y0 - 20),
        min(col_x1, union.x1 + 24),
        min(cap_rect.y0 - 2, union.y1 + 14),
    )
    for b in text_blocks:
        bx0, by0, bx1, by1, btxt = b[0], b[1], b[2], b[3], str(b[4]).strip()
        if not btxt or len(btxt) >= 110:
            continue
        br = fitz.Rect(bx0, by0, bx1, by1)
        if br.y1 <= cap_rect.y0 - 1 and br.y0 >= prose_bottom and expanded.intersects(br):
            union.include_rect(br)

    pad = 8.0
    final_rect = fitz.Rect(
        max(0.0, union.x0 - pad),
        max(0.0, union.y0 - pad),
        min(pw, union.x1 + pad),
        min(cap_rect.y0 - 1.0, union.y1 + pad),
    )
    if final_rect.width < 60 or final_rect.height < 45:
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

    try:
        for pno in range(len(doc)):
            page = doc[pno]
            text_blocks = [b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()]
            cropped_rects: list[Any] = []

            # Tier A: Caption-anchored figure cropping (captures vector charts, TikZ, matplotlib plots)
            for b in text_blocks:
                btxt = " ".join(str(b[4]).split())
                if not _CAPTION_RE.match(btxt):
                    continue
                cap_rect = fitz.Rect(b[0], b[1], b[2], b[3])
                fig_rect = _find_pdf_figure_rect(page, cap_rect, text_blocks)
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
                        caption=btxt[:220],
                        context_after=btxt[:220],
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


def extract_media_from_path(
    input_path: str | Path,
    out_dir: str | Path,
    *,
    min_px: int = 80,
    dpi: int = 220,
    enable_ocr: bool = False,
) -> dict[str, Any]:
    """Scan a file or directory (DOCX / PDF / standalone images) and write `media_manifest.json`."""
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
