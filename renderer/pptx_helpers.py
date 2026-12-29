"""Low-level drawing helpers on top of python-pptx.

`Painter` is the only object component renderers talk to. It:
- resolves every color through the active theme (no hex literals in components),
- records every color / shape bounding box for automated QA,
- applies text budgets (fit / shrink / truncate) and records text overflows,
- writes DrawingML features python-pptx lacks (alpha, gradients, shadows, dashes).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

from lxml import etree
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from .qa import BBox, RegionRecord, TextRecord
from .text_budget import FitResult, fit_text, strip_markup

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

SHAPES = {
    "rect": MSO_SHAPE.RECTANGLE,
    "round": MSO_SHAPE.ROUNDED_RECTANGLE,
    "round_top": MSO_SHAPE.ROUND_2_SAME_RECTANGLE,
    "oval": MSO_SHAPE.OVAL,
    "triangle": MSO_SHAPE.ISOSCELES_TRIANGLE,
    "down_arrow": MSO_SHAPE.DOWN_ARROW,
    "parallelogram": MSO_SHAPE.PARALLELOGRAM,
    "right_brace": MSO_SHAPE.RIGHT_BRACE,
}

ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "justify": PP_ALIGN.JUSTIFY}
ANCHOR = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}

# {{text}} -> highlight color, [[text]] -> accent color
_MARKUP = re.compile(r"(\{\{.*?\}\}|\[\[.*?\]\])")


def resolve_theme_ref(value: Any, theme: dict[str, Any]) -> Any:
    """Resolve `theme.xxx.yyy` references against the loaded theme object."""
    if not isinstance(value, str) or not value.startswith("theme."):
        return value
    current: Any = theme
    for part in value.split(".")[1:]:
        if not isinstance(current, dict) or part not in current:
            raise KeyError(f"Unresolved theme variable reference: {value}")
        current = current[part]
    return current


def _alpha_xml(alpha: float | None) -> str:
    if alpha is None or alpha >= 1:
        return ""
    return f'<a:alpha val="{int(round(max(alpha, 0) * 100000))}"/>'


def _clr(hexv: str, alpha: float | None = None) -> str:
    return f'<a:srgbClr val="{hexv}">{_alpha_xml(alpha)}</a:srgbClr>'


def _el(xml: str):
    """Parse a DrawingML fragment that uses the `a:` prefix."""
    end = xml.index(">")
    if xml[end - 1] == "/":
        end -= 1
    return etree.fromstring(xml[:end] + f' xmlns:a="{A_NS}"' + xml[end:])


class Painter:
    """Theme-aware drawing surface for a single slide."""

    def __init__(self, slide, theme: dict[str, Any]):
        self.slide = slide
        self.theme = theme
        self.colors_used: set[str] = set()
        self.shape_boxes: list[BBox] = []
        self.text_records: list[TextRecord] = []
        self.region_records: list[RegionRecord] = []
        self.picture_regions: set[str] = set()
        self.placeholder_leaks: list[str] = []
        self.warnings: list[str] = []
        self.text_overflows: list[str] = []
        self.shapes_added = 0
        self.current_region = ""
        self.current_component_id = ""
        self.current_render_fn = ""
        self.header_variant_used: str | None = None
        self.toc_active_index: int | None = None
        self.section_badge: str | None = None
        self.is_section_divider: bool = False

    # ------------------------------------------------------------------ theme
    def color(self, ref: str | None) -> str | None:
        if ref is None:
            return None
        colors = self.theme["colors"]
        if isinstance(ref, str) and ref.startswith("theme."):
            val = resolve_theme_ref(ref, self.theme)
        elif isinstance(ref, str) and ref in colors:
            val = colors[ref]
        else:
            raise ValueError(f"Color '{ref}' must be a theme color key or theme.colors.* reference")
        val = str(val).upper()
        self.colors_used.add(val)
        return val.lstrip("#")

    def size(self, ref: Any) -> float:
        if isinstance(ref, (int, float)):
            return float(ref)
        sizes = self.theme["font"]["sizes"]
        if isinstance(ref, str) and ref.startswith("theme."):
            return float(resolve_theme_ref(ref, self.theme))
        if isinstance(ref, str) and ref in sizes:
            return float(sizes[ref])
        raise ValueError(f"Font size '{ref}' must be a number or theme.font.sizes.* reference")

    def font(self, role: str = "body") -> str:
        families = self.theme["font"].get("families", {})
        return families.get(role, self.theme["font"]["family"])

    # ------------------------------------------------------------- bookkeeping
    def _record(self, name: str, x: float, y: float, w: float, h: float, background: bool = False) -> None:
        self.shapes_added += 1
        self.shape_boxes.append(BBox(f"{self.current_region}:{name}", x, y, w, h, is_background=background))

    def record_region(self, name: str, component_id: str, render_fn: str, box: dict[str, float]) -> None:
        self.region_records.append(
            RegionRecord(
                name=name,
                component_id=component_id,
                render_fn=render_fn,
                x=float(box["x"]),
                y=float(box["y"]),
                w=float(box["w"]),
                h=float(box["h"]),
            )
        )

    def record_placeholder(self, note: str) -> None:
        self.placeholder_leaks.append(f"{self.current_region}: {note}")

    def uniform_font_size(
        self,
        items: Iterable[str | list[str]],
        widths: float | Iterable[float],
        heights: float | Iterable[float],
        *,
        size: Any = "body",
        budget: dict | None = None,
        line_spacing: float = 1.0,
        inset: tuple[float, float] = (0.05, 0.03),
        bullet: str | None = None,
        numbered: bool = False,
        min_floor_pt: float | None = None,
    ) -> float:
        """Pre-compute one consistent font size across sibling items so no item shrinks alone."""
        item_list = list(items)
        base_pt = self.size(size)
        if not item_list:
            return base_pt
        w_list = [float(widths)] * len(item_list) if isinstance(widths, (int, float)) else [float(v) for v in widths]
        h_list = [float(heights)] * len(item_list) if isinstance(heights, (int, float)) else [float(v) for v in heights]
        ix, iy = inset
        indent_in = 0.375 if bullet else 0.0
        best_pt = base_pt
        for idx, raw in enumerate(item_list):
            paragraphs = [raw] if isinstance(raw, str) else list(raw)
            paragraphs = [str(p) for p in paragraphs if p is not None]
            if numbered:
                marks = "①②③④⑤⑥⑦⑧⑨⑩"
                paragraphs = [f"{marks[i] if i < len(marks) else str(i + 1)} {t}" for i, t in enumerate(paragraphs)]
            plain = "\n".join(strip_markup(p) for p in paragraphs)
            if not plain.strip():
                continue
            avail_w = max(0.05, w_list[min(idx, len(w_list) - 1)] - 2 * ix - indent_in)
            avail_h = max(0.05, h_list[min(idx, len(h_list) - 1)] - 2 * iy)
            fit = fit_text(plain, avail_w, avail_h, budget, base_pt, slot="uniform_probe", line_spacing=line_spacing)
            best_pt = min(best_pt, fit.font_size_pt)
        if min_floor_pt is not None:
            best_pt = max(float(min_floor_pt), best_pt)
        return round(best_pt * 2.0) / 2.0

    # ------------------------------------------------------------------ styling
    def _style(self, shape, fill=None, line=None, effect=None) -> None:
        el = shape._element
        sp_pr = el.spPr
        for tag in ("a:noFill", "a:solidFill", "a:gradFill", "a:blipFill", "a:pattFill", "a:grpFill", "a:ln", "a:effectLst"):
            for child in sp_pr.findall(qn(tag)):
                sp_pr.remove(child)
        style = el.find(qn("p:style"))
        if style is not None:
            el.remove(style)
        sp_pr.append(_el(fill or "<a:noFill/>"))
        sp_pr.append(_el(line or "<a:ln><a:noFill/></a:ln>"))
        if effect:
            sp_pr.append(_el(effect))

    def fill_xml(self, fill: str | None = None, alpha: float | None = None, gradient: Iterable | None = None, angle: float = 0) -> str:
        if gradient:
            stops = "".join(
                f'<a:gs pos="{int(pos * 100000)}">{_clr(self.color(c), a)}</a:gs>' for pos, c, a in gradient
            )
            return f'<a:gradFill rotWithShape="1"><a:gsLst>{stops}</a:gsLst><a:lin ang="{int(angle * 60000)}" scaled="0"/></a:gradFill>'
        if fill is None:
            return "<a:noFill/>"
        return f"<a:solidFill>{_clr(self.color(fill), alpha)}</a:solidFill>"

    def line_xml(self, color: str | None = None, width_pt: float = 0.75, alpha: float | None = None,
                 dash: str | None = None, cap: str | None = None, gradient: Iterable | None = None, angle: float = 0) -> str:
        if color is None and not gradient:
            return "<a:ln><a:noFill/></a:ln>"
        cap_attr = f' cap="{cap}"' if cap else ""
        inner = self.fill_xml(color, alpha, gradient, angle)
        dash_xml = f'<a:prstDash val="{dash}"/>' if dash else ""
        return f'<a:ln w="{int(width_pt * 12700)}"{cap_attr}>{inner}{dash_xml}</a:ln>'

    def shadow_xml(self, color: str = "text_dark", alpha: float = 0.08, blur_pt: float = 30, dist_pt: float = 3, direction: float = 90) -> str:
        return (
            f'<a:effectLst><a:outerShdw blurRad="{int(blur_pt * 12700)}" dist="{int(dist_pt * 12700)}" '
            f'dir="{int(direction * 60000)}" algn="ctr" rotWithShape="0">{_clr(self.color(color), alpha)}</a:outerShdw></a:effectLst>'
        )

    # ------------------------------------------------------------------ shapes
    def shape(self, kind: str, x: float, y: float, w: float, h: float, *, fill=None, alpha=None, gradient=None,
              angle: float = 0, line=None, line_w: float = 0.75, line_alpha=None, dash=None, line_gradient=None,
              shadow: dict | None = None, radius: float | None = None, rotation: float = 0, flip_v: bool = False,
              name: str = "shape", background: bool = False, adjust: dict | None = None):
        """Add an auto-shape. (x, y, w, h) is the *visual* box, also for rotated shapes."""
        fx, fy, fw, fh = x, y, w, h
        if rotation % 180 == 90:
            cx, cy = x + w / 2, y + h / 2
            fx, fy, fw, fh = cx - h / 2, cy - w / 2, h, w
        shp = self.slide.shapes.add_shape(SHAPES[kind], Inches(fx), Inches(fy), Inches(fw), Inches(fh))
        if radius is not None and kind in ("round", "round_top"):
            shp.adjustments[0] = max(0.0, min(0.5, radius))
            if kind == "round_top" and len(shp.adjustments) > 1:
                shp.adjustments[1] = 0.0
        for idx, val in (adjust or {}).items():
            shp.adjustments[int(idx)] = val
        if rotation:
            shp.rotation = rotation
        if flip_v:
            shp._element.spPr.find(qn("a:xfrm")).set("flipV", "1")
        effect = self.shadow_xml(**shadow) if shadow else None
        self._style(
            shp,
            fill=self.fill_xml(fill, alpha, gradient, angle),
            line=self.line_xml(line, line_w, line_alpha, dash, None, line_gradient, 0),
            effect=effect,
        )
        self._record(name, x, y, w, h, background)
        return shp

    def line(self, x1: float, y1: float, x2: float, y2: float, *, color: str, width_pt: float = 0.75,
             alpha: float | None = None, cap: str | None = None, dash: str | None = None, name: str = "line",
             background: bool = False):
        conn = self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        el = conn._element
        style = el.find(qn("p:style"))
        if style is not None:
            el.remove(style)
        sp_pr = el.spPr
        for child in sp_pr.findall(qn("a:ln")):
            sp_pr.remove(child)
        sp_pr.append(_el(self.line_xml(color, width_pt, alpha, dash, cap)))
        self._record(name, min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1), background)
        return conn

    def polygon(self, points: list[tuple[float, float]], *, fill: str, alpha: float | None = None, name: str = "polygon",
                background: bool = False):
        builder = self.slide.shapes.build_freeform(Inches(points[0][0]), Inches(points[0][1]), scale=1.0)
        builder.add_line_segments([(Inches(px), Inches(py)) for px, py in points[1:]], close=True)
        shp = builder.convert_to_shape()
        self._style(shp, fill=self.fill_xml(fill, alpha))
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        self._record(name, min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), background)
        return shp

    def picture(
        self,
        path: str,
        x: float,
        y: float,
        w: float,
        h: float,
        name: str = "picture",
        *,
        fit: str = "contain",
    ) -> bool:
        """Insert an image into `(x, y, w, h)` without distorting aspect ratio.

        `fit="contain"` (default) preserves the entire chart/diagram/screenshot centered inside
        the box with zero edge cropping; `fit="cover"` center-crops to fill the entire box.
        Returns False if the file is missing or unreadable.
        """
        p = Path(path)
        if not p.exists():
            self.warnings.append(f"[{self.current_region}] image not found: {path}; placeholder drawn")
            return False

        import io

        img_source: str | io.BytesIO = str(p)
        iw = ih = 0
        try:
            from PIL import Image

            with Image.open(p) as im:
                iw, ih = im.size
                if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff"):
                    buf = io.BytesIO()
                    im.convert("RGBA").save(buf, format="PNG")
                    buf.seek(0)
                    img_source = buf
        except Exception as exc:  # pragma: no cover - unreadable binary fallback
            self.warnings.append(f"[{self.current_region}] image unreadable ({p.name}): {exc}; placeholder drawn")
            return False

        if iw > 0 and ih > 0 and fit == "contain":
            img_ratio = iw / ih
            box_ratio = w / max(h, 1e-4)
            if img_ratio >= box_ratio:
                dw = w
                dh = w / img_ratio
            else:
                dh = h
                dw = h * img_ratio
            dx = x + (w - dw) / 2.0
            dy = y + (h - dh) / 2.0
            self.slide.shapes.add_picture(img_source, Inches(dx), Inches(dy), Inches(dw), Inches(dh))
            self._record(name, dx, dy, dw, dh)
        else:
            pic = self.slide.shapes.add_picture(img_source, Inches(x), Inches(y), Inches(w), Inches(h))
            if iw > 0 and ih > 0:
                img_ratio, box_ratio = iw / ih, w / max(h, 1e-4)
                if img_ratio > box_ratio:
                    excess = 1 - box_ratio / img_ratio
                    pic.crop_left = pic.crop_right = excess / 2
                else:
                    excess = 1 - img_ratio / box_ratio
                    pic.crop_top = pic.crop_bottom = excess / 2
            self._record(name, x, y, w, h)

        self.picture_regions.add(self.current_region)
        return True

    # -------------------------------------------------------------------- text
    def text(self, x: float, y: float, w: float, h: float, content: str | list[str], *, size: Any = "body",
             color: str = "text_dark", font: str = "body", bold: bool = False, align: str = "left",
             anchor: str = "middle", highlight: str = "warn", accent: str = "main", bullet: str | None = None,
             numbered: bool = False, line_spacing: float = 1.0, inset: tuple[float, float] = (0.05, 0.03),
             budget: dict | None = None, slot: str = "text", alpha: float | None = None, rotation: float = 0,
             vertical_stack: bool = False, name: str = "text", group: str | None = None, role: str = "body") -> FitResult:
        """Draw text with markup. Applies `budget` (text_budget entry) to fit the box."""
        paragraphs = [content] if isinstance(content, str) else list(content)
        paragraphs = [str(p) for p in paragraphs if p is not None]
        if numbered:
            marks = "①②③④⑤⑥⑦⑧⑨⑩"
            paragraphs = [f"{marks[i] if i < len(marks) else str(i + 1)} {t}" for i, t in enumerate(paragraphs)]
        raw_plain = "\n".join(strip_markup(p) for p in paragraphs)
        if vertical_stack:
            paragraphs = ["\n".join(strip_markup("".join(paragraphs)))]
        base_pt = self.size(size)
        ix, iy = inset
        indent_in = 0.375 if bullet else 0.0
        avail_w = max(0.05, (h if rotation % 180 == 90 else w) - 2 * ix - indent_in)
        avail_h = max(0.05, (w if rotation % 180 == 90 else h) - 2 * iy)
        plain = "\n".join(strip_markup(p) for p in paragraphs)
        budget_for_fit = budget
        if vertical_stack and budget and len(raw_plain) <= int(budget["max_chars"]):
            budget_for_fit = {**budget, "max_chars": max(int(budget["max_chars"]), len(plain))}
        fit = fit_text(plain, avail_w, avail_h, budget_for_fit, base_pt, slot=f"{self.current_region}.{slot}", line_spacing=line_spacing)
        self.warnings.extend(fit.warnings)
        if not fit.fits:
            self.text_overflows.append(f"{self.current_region}.{slot}: needs {fit.needed_h_in:.2f}in > {avail_h:.2f}in")
        if fit.truncated:
            paragraphs = fit.text.split("\n")

        fx, fy, fw, fh = x, y, w, h
        if rotation % 180 == 90:
            cx, cy = x + w / 2, y + h / 2
            fx, fy, fw, fh = cx - h / 2, cy - w / 2, h, w
        tb = self.slide.shapes.add_textbox(Inches(fx), Inches(fy), Inches(fw), Inches(fh))
        if rotation:
            tb.rotation = rotation
        tf = tb.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.margin_left = tf.margin_right = Inches(ix)
        tf.margin_top = tf.margin_bottom = Inches(iy)
        tf.vertical_anchor = ANCHOR[anchor]

        text_hex = self.color(color)
        hl_hex = self.color(highlight)
        ac_hex = self.color(accent)
        family = self.font(font)
        flat: list[str] = []
        for ptext in paragraphs:
            flat.extend(ptext.split("\n") if vertical_stack else [ptext])
        for i, ptext in enumerate(flat):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = ALIGN[align]
            para.line_spacing = line_spacing
            if bullet:
                self._bullet(para, bullet)
            for chunk in _MARKUP.split(ptext):
                if not chunk:
                    continue
                run_hex = text_hex
                if chunk.startswith("{{") and chunk.endswith("}}"):
                    chunk, run_hex = chunk[2:-2], hl_hex
                elif chunk.startswith("[[") and chunk.endswith("]]"):
                    chunk, run_hex = chunk[2:-2], ac_hex
                run = para.add_run()
                run.text = chunk
                self._font(run, family, fit.font_size_pt, bold, run_hex, alpha)
        self._record(name, x, y, w, h)
        self.text_records.append(
            TextRecord(
                region=self.current_region,
                component_id=self.current_component_id,
                render_fn=self.current_render_fn,
                name=name,
                slot=slot,
                x=x,
                y=y,
                w=w,
                h=h,
                font_size_pt=fit.font_size_pt,
                base_font_size_pt=base_pt,
                needed_h_in=fit.needed_h_in,
                avail_h_in=avail_h,
                char_count=len(raw_plain.strip()),
                group=group,
                role=role,
            )
        )
        return fit

    def _font(self, run, family: str, size_pt: float, bold: bool, hexv: str, alpha: float | None) -> None:
        f = run.font
        f.size = Pt(size_pt)
        f.bold = bold
        from pptx.dml.color import RGBColor

        f.color.rgb = RGBColor.from_string(hexv)
        if alpha is not None and alpha < 1:
            clr = run._r.find(qn("a:rPr")).find(qn("a:solidFill")).find(qn("a:srgbClr"))
            clr.append(_el(_alpha_xml(alpha)))
        r_pr = run._r.get_or_add_rPr()
        latin = r_pr.get_or_add_latin()
        latin.set("typeface", family)
        ea = _el(f'<a:ea typeface="{family}"/>')
        latin.addnext(ea)
        r_pr.set("lang", "zh-CN")

    def _bullet(self, para, char: str) -> None:
        p_pr = para._p.get_or_add_pPr()
        p_pr.set("marL", str(int(Inches(0.375))))
        p_pr.set("indent", str(-int(Inches(0.375))))
        for tag in ("a:buNone", "a:buChar", "a:buFont"):
            for child in p_pr.findall(qn(tag)):
                p_pr.remove(child)
        if char == "arrow":
            p_pr.append(_el('<a:buFont typeface="Wingdings" pitchFamily="2" charset="2"/>'))
            p_pr.append(_el('<a:buChar char="&#216;"/>'))
        else:
            p_pr.append(_el(f'<a:buChar char="{char}"/>'))


def inches_to_emu(value: float) -> int:
    return int(Emu(Inches(value)))
