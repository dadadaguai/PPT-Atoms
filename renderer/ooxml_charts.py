"""Parse and render native OOXML DrawingML charts from `.pptx` and `.xlsx` files.

Zero external binary dependencies:
- Parses `c:chartSpace` XML (`barChart`, `lineChart`, `pieChart`, `doughnutChart`,
  `scatterChart`, `areaChart`, `radarChart`) from either `ppt/charts/chart*.xml`
  or `xl/charts/chart*.xml`.
- Supports cached values (`c:strCache` / `c:numCache`) AND optional Excel cell-range
  fallback lookup (`Sheet1!$B$2:$B$6`) when workbooks were generated without caches.
- Renders a crisp high-resolution PNG preview using Pillow (or `matplotlib` if available)
  so extracted charts can be visually inspected immediately or re-plotted from `chart_data`.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont

_C_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"
_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

_CHART_PALETTE = [
    (37, 99, 235),   # cobalt blue
    (220, 38, 38),   # crimson red
    (16, 185, 129),  # emerald green
    (245, 158, 11),  # amber
    (124, 58, 237),  # violet
    (14, 165, 233),  # sky
]

_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in _FONT_CANDIDATES:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _extract_cache_points(parent: ET.Element | None) -> list[str]:
    if parent is None:
        return []
    pts: dict[int, str] = {}
    for cache_tag in ("strCache", "numCache"):
        cache = parent.find(f".//{{{_C_NS}}}{cache_tag}")
        if cache is None:
            continue
        for pt in cache.findall(f"{{{_C_NS}}}pt"):
            idx_s = pt.attrib.get("idx", "")
            v_el = pt.find(f"{{{_C_NS}}}v")
            if idx_s.isdigit() and v_el is not None and v_el.text is not None:
                pts[int(idx_s)] = v_el.text.strip()
        if pts:
            break
    if not pts:
        # Handle literal string/numeric arrays (`strLit` / `numLit`)
        for lit_tag in ("strLit", "numLit"):
            lit = parent.find(f".//{{{_C_NS}}}{lit_tag}")
            if lit is None:
                continue
            for pt in lit.findall(f"{{{_C_NS}}}pt"):
                idx_s = pt.attrib.get("idx", "")
                v_el = pt.find(f"{{{_C_NS}}}v")
                if idx_s.isdigit() and v_el is not None and v_el.text is not None:
                    pts[int(idx_s)] = v_el.text.strip()
            if pts:
                break
    return [pts[k] for k in sorted(pts)]


def _extract_formula(parent: ET.Element | None) -> str:
    if parent is None:
        return ""
    f_el = parent.find(f".//{{{_C_NS}}}f")
    return (f_el.text or "").strip() if f_el is not None else ""


def _to_float_list(raw: list[str]) -> list[float]:
    out: list[float] = []
    for item in raw:
        try:
            out.append(float(item))
        except (TypeError, ValueError):
            out.append(0.0)
    return out


def parse_ooxml_chart_xml(
    xml_bytes: bytes,
    *,
    formula_resolver: Callable[[str], list[str]] | None = None,
) -> dict[str, Any]:
    """Parse a DrawingML `chart*.xml` document into structured `chart_data`."""
    root = ET.fromstring(xml_bytes)

    # 1. Chart title
    title = ""
    title_el = root.find(f".//{{{_C_NS}}}title")
    if title_el is not None:
        texts = [t.text.strip() for t in title_el.iter(f"{{{_A_NS}}}t") if t.text and t.text.strip()]
        if texts:
            title = " ".join(texts)
        else:
            v_texts = [v.text.strip() for v in title_el.iter(f"{{{_C_NS}}}v") if v.text and v.text.strip()]
            title = " ".join(v_texts)

    # 2. Detect chart plot element & type
    plot_area = root.find(f".//{{{_C_NS}}}plotArea")
    chart_type = "column"
    chart_els: list[tuple[str, ET.Element]] = []
    tag_map = {
        "barChart": "bar",
        "bar3DChart": "bar",
        "lineChart": "line",
        "line3DChart": "line",
        "pieChart": "pie",
        "pie3DChart": "pie",
        "doughnutChart": "doughnut",
        "scatterChart": "scatter",
        "areaChart": "area",
        "area3DChart": "area",
        "radarChart": "radar",
    }
    if plot_area is not None:
        for child in list(plot_area):
            local = child.tag.split("}")[-1]
            if local in tag_map:
                ctype = tag_map[local]
                if ctype == "bar":
                    bdir = child.find(f"{{{_C_NS}}}barDir")
                    val = bdir.attrib.get("val", "col") if bdir is not None else "col"
                    ctype = "bar" if val == "bar" else "column"
                chart_els.append((ctype, child))

    if len(chart_els) == 1:
        chart_type = chart_els[0][0]
    elif len(chart_els) > 1:
        chart_type = chart_els[0][0]

    # 3. Extract categories & series
    categories: list[str] = []
    series: list[dict[str, Any]] = []
    for ctype, cel in chart_els:
        for s_idx, ser in enumerate(cel.findall(f"{{{_C_NS}}}ser"), 1):
            # Series name
            tx = ser.find(f"{{{_C_NS}}}tx")
            s_name = ""
            if tx is not None:
                v_el = tx.find(f".//{{{_C_NS}}}v")
                if v_el is not None and v_el.text:
                    s_name = v_el.text.strip()
                elif formula_resolver:
                    f_str = _extract_formula(tx)
                    resolved = formula_resolver(f_str) if f_str else []
                    if resolved:
                        s_name = resolved[0]
            if not s_name:
                s_name = f"Series {len(series) + 1}"

            # Categories (or X values for scatter)
            cat_el = ser.find(f"{{{_C_NS}}}cat")
            if cat_el is None:
                cat_el = ser.find(f"{{{_C_NS}}}xVal")
            cat_vals = _extract_cache_points(cat_el)
            if not cat_vals and formula_resolver and cat_el is not None:
                f_str = _extract_formula(cat_el)
                if f_str:
                    cat_vals = formula_resolver(f_str)
            if cat_vals and not categories:
                categories = cat_vals

            # Numeric values (or Y values for scatter)
            val_el = ser.find(f"{{{_C_NS}}}val")
            if val_el is None:
                val_el = ser.find(f"{{{_C_NS}}}yVal")
            raw_vals = _extract_cache_points(val_el)
            if not raw_vals and formula_resolver and val_el is not None:
                f_str = _extract_formula(val_el)
                if f_str:
                    raw_vals = formula_resolver(f_str)
            num_vals = _to_float_list(raw_vals)
            if num_vals:
                series.append({"name": s_name, "type": ctype, "values": num_vals})

    max_len = max((len(s["values"]) for s in series), default=0)
    if not categories and max_len > 0:
        categories = [str(i + 1) for i in range(max_len)]
    elif len(categories) < max_len:
        categories.extend(str(i + 1) for i in range(len(categories), max_len))

    return {
        "chart_type": chart_type,
        "title": title,
        "categories": categories,
        "series": series,
    }


def _fmt_num(val: float) -> str:
    if abs(val) >= 1000:
        return f"{val:,.0f}"
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.2f}".rstrip("0").rstrip(".")


def _truncate(text: str, max_chars: int) -> str:
    return text if len(text) <= max_chars else text[: max(1, max_chars - 1)] + "…"


def render_chart_preview(chart_data: dict[str, Any], out_path: Path, size: tuple[int, int] = (1200, 720)) -> bool:
    """Render structured `chart_data` to a crisp PNG preview using pure Pillow."""
    series = chart_data.get("series") or []
    categories = chart_data.get("categories") or []
    if not series:
        return False

    w, h = size
    im = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(im)

    f_title = _load_font(28)
    f_legend = _load_font(18)
    f_axis = _load_font(17)
    f_val = _load_font(15)

    title = str(chart_data.get("title") or "").strip()
    top_y = 26
    if title:
        tb = draw.textbbox((0, 0), title, font=f_title)
        tw = tb[2] - tb[0]
        draw.text(((w - tw) // 2, top_y), title, fill=(15, 23, 42), font=f_title)
        top_y += 48

    # Legend strip
    ctype = str(chart_data.get("chart_type") or "column")
    if ctype not in ("pie", "doughnut"):
        lx = 90
        ly = top_y
        for idx, ser in enumerate(series[:6]):
            col = _CHART_PALETTE[idx % len(_CHART_PALETTE)]
            draw.rectangle([lx, ly + 4, lx + 18, ly + 20], fill=col)
            lbl = _truncate(str(ser["name"]), 22)
            draw.text((lx + 24, ly), lbl, fill=(51, 65, 85), font=f_legend)
            lb = draw.textbbox((0, 0), lbl, font=f_legend)
            lx += (lb[2] - lb[0]) + 46
            if lx > w - 180:
                lx = 90
                ly += 28
        top_y = ly + 36

    if ctype in ("pie", "doughnut"):
        vals = [max(0.0, v) for v in series[0]["values"]]
        total = sum(vals)
        if total <= 0:
            return False
        cx, cy = int(w * 0.36), int((top_y + h - 40) / 2)
        radius = min(int(w * 0.26), int((h - top_y - 70) / 2))
        bbox = [cx - radius, cy - radius, cx + radius, cy + radius]
        start_ang = -90.0
        for idx, v in enumerate(vals):
            sweep = 360.0 * (v / total)
            col = _CHART_PALETTE[idx % len(_CHART_PALETTE)]
            draw.pieslice(bbox, start_ang, start_ang + sweep, fill=col, outline=(255, 255, 255), width=3)
            start_ang += sweep
        if ctype == "doughnut":
            ir = int(radius * 0.52)
            draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(255, 255, 255))
        # Right legend with percentages
        leg_x = int(w * 0.67)
        leg_y = max(top_y + 20, cy - min(len(vals), 10) * 18)
        for idx, v in enumerate(vals[:12]):
            col = _CHART_PALETTE[idx % len(_CHART_PALETTE)]
            cat = _truncate(categories[idx] if idx < len(categories) else f"Item {idx + 1}", 18)
            pct = 100.0 * v / total
            draw.rectangle([leg_x, leg_y + 4, leg_x + 18, leg_y + 20], fill=col)
            draw.text((leg_x + 26, leg_y), f"{cat}  ({_fmt_num(v)}, {pct:.1f}%)", fill=(30, 41, 59), font=f_legend)
            leg_y += 34
        im.save(out_path, format="PNG")
        return True

    # Cartesian plot area
    left_x, right_x = 108, w - 48
    bottom_y = h - 96
    plot_w = max(200, right_x - left_x)
    plot_h = max(180, bottom_y - top_y)

    all_vals = [v for s in series for v in s["values"]]
    vmin = min(0.0, min(all_vals))
    vmax = max(all_vals)
    if vmax <= vmin:
        vmax = vmin + 1.0
    vmax = vmax * 1.12 if vmax > 0 else vmax

    def _y_of(v: float) -> int:
        return int(bottom_y - ((v - vmin) / (vmax - vmin)) * plot_h)

    if ctype == "bar":
        # Horizontal bar chart
        n_cats = max(1, len(categories))
        n_ser = len(series)
        left_x = 180
        plot_w = max(200, right_x - left_x)
        # Vertical gridlines
        for step in range(5):
            gv = vmin + (vmax - vmin) * step / 4.0
            gx = int(left_x + (step / 4.0) * plot_w)
            draw.line([(gx, top_y), (gx, bottom_y)], fill=(226, 232, 240), width=1)
            lbl = _fmt_num(gv)
            lb = draw.textbbox((0, 0), lbl, font=f_axis)
            draw.text((gx - (lb[2] - lb[0]) // 2, bottom_y + 12), lbl, fill=(71, 85, 105), font=f_axis)
        draw.line([(left_x, top_y), (left_x, bottom_y)], fill=(100, 116, 139), width=2)
        group_h = plot_h / n_cats
        bar_h = max(8, int((group_h * 0.72) / max(n_ser, 1)))
        for ci in range(n_cats):
            gy = top_y + ci * group_h
            cat = _truncate(categories[ci], 14)
            cb = draw.textbbox((0, 0), cat, font=f_axis)
            draw.text((left_x - (cb[2] - cb[0]) - 12, int(gy + group_h / 2 - 10)), cat, fill=(30, 41, 59), font=f_axis)
            start_y = gy + (group_h - bar_h * n_ser) / 2
            for si, ser in enumerate(series):
                val = ser["values"][ci] if ci < len(ser["values"]) else 0.0
                bx1 = int(left_x + ((val - vmin) / (vmax - vmin)) * plot_w)
                by0 = int(start_y + si * bar_h)
                col = _CHART_PALETTE[si % len(_CHART_PALETTE)]
                draw.rectangle([left_x + 1, by0, max(left_x + 2, bx1), by0 + bar_h - 2], fill=col)
                draw.text((bx1 + 6, by0 + max(0, bar_h // 2 - 9)), _fmt_num(val), fill=(51, 65, 85), font=f_val)
        im.save(out_path, format="PNG")
        return True

    # Horizontal gridlines & Y ticks
    for step in range(5):
        gv = vmin + (vmax - vmin) * step / 4.0
        gy = _y_of(gv)
        draw.line([(left_x, gy), (right_x, gy)], fill=(226, 232, 240), width=1)
        lbl = _fmt_num(gv)
        lb = draw.textbbox((0, 0), lbl, font=f_axis)
        draw.text((left_x - (lb[2] - lb[0]) - 12, gy - 10), lbl, fill=(71, 85, 105), font=f_axis)

    draw.line([(left_x, top_y), (left_x, bottom_y)], fill=(100, 116, 139), width=2)
    draw.line([(left_x, bottom_y), (right_x, bottom_y)], fill=(100, 116, 139), width=2)

    n_cats = max(1, len(categories))
    n_ser = len(series)
    group_w = plot_w / n_cats
    zero_y = _y_of(0.0)

    # X category labels (thin out automatically if many categories)
    tick_step = max(1, math.ceil(n_cats / 12))
    for ci in range(0, n_cats, tick_step):
        cx = int(left_x + (ci + 0.5) * group_w)
        cat = _truncate(categories[ci], 12)
        cb = draw.textbbox((0, 0), cat, font=f_axis)
        draw.text((cx - (cb[2] - cb[0]) // 2, bottom_y + 14), cat, fill=(30, 41, 59), font=f_axis)

    if ctype in ("line", "area", "scatter"):
        for si, ser in enumerate(series):
            col = _CHART_PALETTE[si % len(_CHART_PALETTE)]
            pts = []
            for ci, val in enumerate(ser["values"]):
                px = int(left_x + (ci + 0.5) * group_w)
                py = _y_of(val)
                pts.append((px, py))
            if ctype in ("line", "area") and len(pts) >= 2:
                draw.line(pts, fill=col, width=4)
            for px, py in pts:
                draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=col, outline=(255, 255, 255), width=2)
    else:
        # Vertical clustered columns
        bar_w = max(8, int((group_w * 0.72) / max(n_ser, 1)))
        show_labels = (n_cats * n_ser) <= 18
        for ci in range(n_cats):
            gx = left_x + ci * group_w
            start_x = gx + (group_w - bar_w * n_ser) / 2
            for si, ser in enumerate(series):
                val = ser["values"][ci] if ci < len(ser["values"]) else 0.0
                bx0 = int(start_x + si * bar_w)
                bx1 = bx0 + max(6, bar_w - 3)
                by = _y_of(val)
                col = _CHART_PALETTE[si % len(_CHART_PALETTE)]
                y_top, y_bot = (by, zero_y) if val >= 0 else (zero_y, by)
                draw.rectangle([bx0, y_top, bx1, y_bot], fill=col)
                if show_labels:
                    vl = _fmt_num(val)
                    vb = draw.textbbox((0, 0), vl, font=f_val)
                    draw.text(((bx0 + bx1 - (vb[2] - vb[0])) // 2, max(top_y, y_top - 22)), vl, fill=(51, 65, 85), font=f_val)

    im.save(out_path, format="PNG")
    return True


def col_letters_to_index(letters: str) -> int:
    """Convert Excel column letters (e.g. 'A', 'AB') to 1-based column index."""
    idx = 0
    for ch in letters.upper():
        if "A" <= ch <= "Z":
            idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


_RANGE_RE = re.compile(
    r"^(?:'([^']+)'|([^'!]+))!\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?$",
    re.IGNORECASE,
)


def resolve_excel_formula(formula: str, sheets_cells: dict[str, dict[tuple[int, int], str]]) -> list[str]:
    """Resolve a simple Excel sheet cell/range reference like `Sheet1!$B$2:$B$6`."""
    m = _RANGE_RE.match(formula.strip())
    if not m:
        return []
    sheet_name = m.group(1) or m.group(2) or ""
    cells = sheets_cells.get(sheet_name)
    if not cells:
        return []
    c1, r1 = col_letters_to_index(m.group(3)), int(m.group(4))
    c2 = col_letters_to_index(m.group(5)) if m.group(5) else c1
    r2 = int(m.group(6)) if m.group(6) else r1
    out: list[str] = []
    for r in range(min(r1, r2), max(r1, r2) + 1):
        for c in range(min(c1, c2), max(c1, c2) + 1):
            val = cells.get((c, r), "")
            if val != "":
                out.append(val)
    return out
