"""Extended structural components extracted from PPT A (section divider, 4-way hub,
Gantt bar table, and vertical rail timeline).
"""

from __future__ import annotations

from typing import Any

from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from . import register_component
from ..pptx_helpers import Painter


@register_component("section_divider")
def render_section_divider(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render clean full-slide section transition divider (PART 01 + Title)."""
    painter.is_section_divider = True
    canvas = theme["canvas"]
    cw, ch = float(canvas["w_in"]), float(canvas["h_in"])
    budgets = component.get("text_budget", {})

    # Top subtle header strip & bottom footer strip
    painter.shape("rect", 0.0, 0.0, cw, 0.72, fill="surface_light", name="sd_top_strip", background=True)
    painter.line(0.45, 0.72, cw - 0.45, 0.72, color="light", width_pt=0.8, name="sd_top_rule")
    painter.shape("rect", 0.0, ch - 0.56, cw, 0.56, fill="surface_light", name="sd_bot_strip", background=True)
    painter.line(0.45, ch - 0.56, cw - 0.45, ch - 0.56, color="light", width_pt=0.8, name="sd_bot_rule")

    top_tag = slot_data.get("top_tag", "")
    logo_label = slot_data.get("logo_label", "")
    footer_note = slot_data.get("footer_note", "")
    if top_tag:
        painter.text(0.55, 0.14, 5.0, 0.44, top_tag, size="caption", color="main", font="body", bold=True, align="left", budget=budgets.get("meta"), slot="top_tag", name="sd_top_tag", role="micro")
    if logo_label:
        painter.text(cw - 3.6, 0.14, 3.05, 0.44, logo_label, size="caption", color="text_mid", font="body", bold=True, align="right", budget=budgets.get("meta"), slot="logo", name="sd_logo", role="micro")
    if footer_note:
        painter.text(0.55, ch - 0.48, 6.0, 0.40, footer_note, size="caption", color="main", font="body", bold=True, align="left", budget=budgets.get("meta"), slot="footer_note", name="sd_bot_note", role="micro")

    # Center PART label + giant number + section title
    kicker = slot_data.get("kicker", "PART")
    num = slot_data.get("number", "01")
    title = slot_data.get("title", "")
    subtitle = slot_data.get("subtitle", "")

    cy = ch * 0.36
    painter.shape("rect", 0.0, cy - 0.45, cw, 2.25, fill="bg_tint", alpha=0.55, name="sd_center_band", background=True)
    painter.text(0.95, cy - 0.25, 2.4, 0.40, f"{kicker}  >>", size="body", color="mid", font="numeral", bold=True, align="left", budget=budgets.get("meta"), slot="kicker", name="sd_kicker")

    painter.text(0.90, cy + 0.18, 1.80, 1.10, num, size="big_number", color="main", font="numeral", bold=True, align="left", budget=budgets.get("number"), slot="number", name="sd_number")
    painter.text(2.85, cy + 0.22, cw - 3.60, 1.05, title, size=44, color="main", font="display", bold=True, align="left", budget=budgets.get("title"), slot="title", name="sd_title")

    if subtitle:
        painter.text(2.85, cy + 1.30, cw - 3.60, 0.42, subtitle, size="pill", color="text_mid", font="body", bold=False, align="left", budget=budgets.get("meta"), slot="subtitle", name="sd_subtitle")

    return {"warnings": []}


@register_component("hub_four_quadrants")
def render_hub_four_quadrants(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render center circular hub connected to Top, Bottom, Left, Right cards (PPT A Slide 13)."""
    budgets = component.get("text_budget", {})
    hub_text = slot_data.get("hub", "核心主题")
    cards = {
        "top": slot_data.get("top", {}),
        "bottom": slot_data.get("bottom", {}),
        "left": slot_data.get("left", {}),
        "right": slot_data.get("right", {}),
    }

    cx = box["x"] + box["w"] / 2.0
    cy = box["y"] + box["h"] / 2.0
    hub_d = min(1.85, box["h"] * 0.34, box["w"] * 0.18)

    tb_w = min(4.80, box["w"] * 0.40)
    tb_h = min(1.42, (box["h"] - hub_d) / 2.0 - 0.30)
    lr_w = min(3.90, (box["w"] - hub_d) / 2.0 - 0.38)
    lr_h = min(2.35, box["h"] * 0.42)

    positions = {
        "top": (cx - tb_w / 2.0, box["y"]),
        "bottom": (cx - tb_w / 2.0, box["y"] + box["h"] - tb_h),
        "left": (box["x"], cy - lr_h / 2.0),
        "right": (box["x"] + box["w"] - lr_w, cy - lr_h / 2.0),
    }
    sizes = {
        "top": (tb_w, tb_h),
        "bottom": (tb_w, tb_h),
        "left": (lr_w, lr_h),
        "right": (lr_w, lr_h),
    }

    # Connector lines behind hub and cards
    painter.line(cx, box["y"] + tb_h, cx, box["y"] + box["h"] - tb_h, color="main", width_pt=1.5, name="hub_v_line")
    painter.line(box["x"] + lr_w, cy, box["x"] + box["w"] - lr_w, cy, color="main", width_pt=1.5, name="hub_h_line")

    sides = ("top", "bottom", "left", "right")
    hub_hdrs = [cards[s].get("header", "") if isinstance(cards[s], dict) else "" for s in sides]
    hub_bodies = [cards[s].get("body", str(cards[s])) if isinstance(cards[s], dict) else str(cards[s]) for s in sides]
    uniform_hub_hdr = painter.uniform_font_size(
        [h for h in hub_hdrs if h], min(tb_w, lr_w) - 0.16, 0.38, size="body", budget=budgets.get("header")
    ) if any(hub_hdrs) else painter.size("body")
    uniform_hub_body = painter.uniform_font_size(
        hub_bodies,
        [sizes[s][0] - 0.24 for s in sides],
        [max(0.3, sizes[s][1] - (0.38 if hub_hdrs[i] else 0.0) - 0.08) for i, s in enumerate(sides)],
        size="body",
        budget=budgets.get("body"),
    )

    for i, side in enumerate(sides):
        x, y = positions[side]
        w, h = sizes[side]
        hdr = hub_hdrs[i]
        body = hub_bodies[i]

        painter.shape("round", x, y, w, h, fill="white", line="main", line_w=0.8, radius=0.04, shadow={"color": "text_dark", "alpha": 0.06, "blur_pt": 14, "dist_pt": 2}, name=f"hub_{side}_bg", background=True)
        hh = 0.38 if hdr else 0.0
        if hdr:
            painter.shape("round_top", x, y, w, hh, fill="main", radius=0.04, name=f"hub_{side}_hdr", background=True)
            painter.text(x + 0.08, y, w - 0.16, hh, hdr, size=uniform_hub_hdr, color="white", font="display", bold=True, align="center", budget=budgets.get("header"), slot=f"{side}_header", name=f"hub_{side}_htxt", group="hub_headers")
        painter.text(x + 0.12, y + hh + 0.04, w - 0.24, max(0.3, h - hh - 0.08), body, size=uniform_hub_body, color="text_dark", font="body", bold=False, align="left", anchor="middle", budget=budgets.get("body"), slot=f"{side}_body", name=f"hub_{side}_btxt", group="hub_bodies")

    # Center circular hub
    painter.shape("oval", cx - hub_d / 2.0, cy - hub_d / 2.0, hub_d, hub_d, fill="warn", line="white", line_w=3.0, shadow={"color": "warn", "alpha": 0.18, "blur_pt": 16, "dist_pt": 2}, name="hub_center_circle", background=True)
    painter.text(cx - hub_d * 0.42, cy - hub_d * 0.34, hub_d * 0.84, hub_d * 0.68, hub_text, size="pill", color="white", font="display", bold=True, align="center", budget=budgets.get("hub"), slot="hub", name="hub_center_txt")

    return {"warnings": []}


@register_component("gantt_bar_table")
def render_gantt_bar_table(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render structured schedule table with horizontal progress bars across time periods (PPT A Slide 21)."""
    budgets = component.get("text_budget", {})
    periods = list(slot_data.get("periods", ["第一年", "第二年", "第三年"]))
    rows = list(slot_data.get("rows", []))
    if not rows:
        return {"warnings": []}

    col_idx_w = box["w"] * 0.07
    col_task_w = box["w"] * 0.33
    col_owner_w = box["w"] * 0.20
    gantt_w = box["w"] - col_idx_w - col_task_w - col_owner_w
    per_w = gantt_w / max(len(periods), 1)

    hdr_h = 0.50
    n_rows = len(rows)
    row_h = (box["h"] - hdr_h) / n_rows

    # Header row (domain-neutral defaults, overridable via slot_data)
    idx_hdr = str(slot_data.get("index_header", "序号"))
    content_hdr = str(slot_data.get("content_header", "工作内容 / 任务"))
    owner_hdr = str(slot_data.get("owner_header", "阶段 / 责任模块"))
    headers = [(idx_hdr, col_idx_w), (content_hdr, col_task_w), (owner_hdr, col_owner_w)]
    cx = box["x"]
    for hi, (htxt, hw) in enumerate(headers):
        painter.shape("rect", cx, box["y"], hw, hdr_h, fill="main", line="white", line_w=0.6, name=f"gbt_hdr_{hi + 1}", background=True)
        painter.text(cx + 0.04, box["y"], hw - 0.08, hdr_h, htxt, size="body", color="white", font="display", bold=True, align="center", budget=budgets.get("header"), slot=f"header_{hi + 1}", name=f"gbt_htxt_{hi + 1}")
        cx += hw
    uniform_per_pt = painter.uniform_font_size(periods, per_w - 0.04, hdr_h, size="body", budget=budgets.get("header"))
    for pi, ptxt in enumerate(periods):
        px = cx + pi * per_w
        painter.shape("rect", px, box["y"], per_w, hdr_h, fill="main", line="white", line_w=0.6, name=f"gbt_per_{pi + 1}", background=True)
        painter.text(px + 0.02, box["y"], per_w - 0.04, hdr_h, ptxt, size=uniform_per_pt, color="white", font="display", bold=True, align="center", budget=budgets.get("header"), slot=f"per_{pi + 1}", name=f"gbt_ptxt_{pi + 1}", group="gbt_periods")

    # Data rows + horizontal Gantt bars
    uniform_task_pt = painter.uniform_font_size(
        [r.get("content", "") for r in rows], col_task_w - 0.16, row_h - 0.06, size="body", budget=budgets.get("cell")
    )
    uniform_tag_pt = painter.uniform_font_size(
        [r.get("tag", "") for r in rows], col_owner_w - 0.16, row_h - 0.06, size="body", budget=budgets.get("cell")
    )
    for ri, row in enumerate(rows):
        ry = box["y"] + hdr_h + ri * row_h
        bg = "surface_light" if ri % 2 == 0 else "white"
        painter.shape("rect", box["x"], ry, box["w"], row_h, fill=bg, line="border_muted", line_w=0.5, name=f"gbt_row_bg_{ri + 1}", background=True)

        cells = [
            (str(ri + 1), col_idx_w, "center", "numeral", "body", "gbt_idx"),
            (row.get("content", ""), col_task_w, "left", "body", uniform_task_pt, "gbt_tasks"),
            (row.get("tag", ""), col_owner_w, "center", "body", uniform_tag_pt, "gbt_tags"),
        ]
        rx = box["x"]
        for ci, (ctxt, cw_i, aln, fnt, sz, grp) in enumerate(cells):
            painter.line(rx + cw_i, ry, rx + cw_i, ry + row_h, color="border_muted", width_pt=0.5, name=f"gbt_vdiv_{ri}_{ci}")
            painter.text(rx + 0.08, ry + 0.03, cw_i - 0.16, row_h - 0.06, ctxt, size=sz, color="main" if ci == 0 else "text_dark", font=fnt, bold=(ci == 0), align=aln, budget=budgets.get("cell"), slot=f"cell_{ri}_{ci}", name=f"gbt_c_{ri}_{ci}", group=grp)
            rx += cw_i

        # Period grid dividers inside Gantt zone
        for pi in range(1, len(periods)):
            gx = rx + pi * per_w
            painter.line(gx, ry, gx, ry + row_h, color="border_muted", width_pt=0.5, dash="dash", name=f"gbt_gdiv_{ri}_{pi}")

        start = max(0.0, float(row.get("start", 0.0)))
        span = max(0.2, float(row.get("span", 1.0)))
        bx = rx + start * per_w + 0.06
        bw = min(rx + gantt_w - bx - 0.06, span * per_w - 0.12)
        bar_h = min(0.24, row_h * 0.36)
        by = ry + (row_h - bar_h) / 2.0
        painter.shape("round", bx, by, max(0.25, bw), bar_h, fill="warn" if row.get("highlight", False) else "main", radius=0.5, name=f"gbt_bar_{ri + 1}", background=True)

    return {"warnings": []}


@register_component("vertical_timeline")
def render_vertical_timeline(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render vertical milestone rail with circular nodes, bold titles, and descriptions (PPT A Slide 33)."""
    budgets = component.get("text_budget", {})
    items = list(slot_data.get("items", []))
    if not items:
        return {"warnings": []}

    n = len(items)
    rail_x = box["x"] + 0.42
    node_d = 0.24
    row_h = box["h"] / n

    first_cy = box["y"] + row_h * 0.28
    last_cy = box["y"] + (n - 1) * row_h + row_h * 0.28
    if n > 1:
        painter.line(rail_x, first_cy, rail_x, last_cy, color="main", width_pt=2.0, name="vt_rail_line")

    tx = rail_x + 0.36
    tw = max(1.0, box["x"] + box["w"] - tx - 0.12)
    title_h = 0.38
    uniform_vt_ttl = painter.uniform_font_size(
        [it.get("title", "") for it in items], tw - 0.28, title_h, size="pill", budget=budgets.get("title")
    )
    uniform_vt_body = painter.uniform_font_size(
        [it.get("body", "") for it in items], tw - 0.28, max(0.3, row_h - 0.24 - title_h), size="body", budget=budgets.get("body")
    )

    for idx, item in enumerate(items):
        ry = box["y"] + idx * row_h
        ny = ry + row_h * 0.28 - node_d / 2.0
        painter.shape("oval", rail_x - node_d / 2.0, ny, node_d, node_d, fill="warn" if idx == n - 1 else "main", line="white", line_w=1.5, name=f"vt_node_{idx + 1}", background=True)

        painter.shape("round", tx, ry + 0.06, tw, row_h - 0.14, fill="surface_light", line="border_muted", line_w=0.6, radius=0.05, name=f"vt_card_bg_{idx + 1}", background=True)
        painter.text(tx + 0.14, ry + 0.10, tw - 0.28, title_h, item.get("title", ""), size=uniform_vt_ttl, color="main", font="display", bold=True, align="left", budget=budgets.get("title"), slot=f"title_{idx + 1}", name=f"vt_ttl_{idx + 1}", group="vt_titles")
        painter.text(tx + 0.14, ry + 0.10 + title_h, tw - 0.28, max(0.3, row_h - 0.24 - title_h), item.get("body", ""), size=uniform_vt_body, color="text_dark", font="body", bold=False, align="left", anchor="top", budget=budgets.get("body"), slot=f"body_{idx + 1}", name=f"vt_body_{idx + 1}", group="vt_bodies")

    return {"warnings": []}
