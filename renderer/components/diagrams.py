"""Diagram, comparison table, and step-flow component renderers."""

from __future__ import annotations

from typing import Any

from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from . import register_component
from .panels import _draw_media_slot
from ..pptx_helpers import Painter


@register_component("brace_tree")
def render_brace_tree(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render 1-to-N bracket hierarchy diagram with optional right-side stacked media."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    painter.shape(
        "round",
        box["x"],
        box["y"],
        box["w"],
        box["h"],
        fill="white",
        line="border_muted",
        line_w=0.5,
        radius=0.02,
        shadow={"color": "text_dark", "alpha": 0.07, "blur_pt": 18, "dist_pt": 2},
        name="tree_card_bg",
        background=True,
    )

    pad = 0.16
    ix, iy = box["x"] + pad, box["y"] + pad
    iw, ih = box["w"] - 2 * pad, box["h"] - 2 * pad

    media = list(slot_data.get("media", []))
    tree_w = iw * (0.58 if media else 1.0)
    media_w = iw - tree_w - 0.16 if media else 0.0

    # Left root node -> right brace -> stacked branch nodes
    root_w = tree_w * 0.40
    brace_w = tree_w * 0.08
    branch_w = tree_w - root_w - brace_w - 0.08

    root_h = min(1.0, ih * 0.34)
    root_y = iy + (ih - root_h) / 2.0
    painter.shape(
        "rect",
        ix,
        root_y,
        root_w,
        root_h,
        fill="main",
        name="tree_root_bg",
        background=True,
    )
    painter.text(
        ix + 0.06,
        root_y + 0.04,
        root_w - 0.12,
        root_h - 0.08,
        slot_data.get("root", ""),
        size=params.get("node_size", "pill"),
        color="white",
        font="body",
        bold=True,
        align="center",
        budget=budgets.get("root"),
        slot="root",
        name="tree_root_txt",
    )

    brace_x = ix + root_w + 0.03
    painter.shape(
        "right_brace",
        brace_x,
        iy + ih * 0.08,
        brace_w,
        ih * 0.84,
        line="main",
        line_w=1.5,
        name="tree_brace",
        background=True,
    )

    branches = list(slot_data.get("branches", []))
    if branches:
        n = len(branches)
        gap_b = 0.18
        bh = min(0.72, (ih - gap_b * (n - 1)) / n)
        total_bh = n * bh + (n - 1) * gap_b
        start_by = iy + (ih - total_bh) / 2.0
        bx = brace_x + brace_w + 0.05
        uniform_branch_pt = painter.uniform_font_size(
            branches,
            branch_w - 0.12,
            bh - 0.06,
            size=params.get("node_size", "pill"),
            budget=budgets.get("branches"),
        )
        for idx, btxt in enumerate(branches):
            by = start_by + idx * (bh + gap_b)
            painter.shape(
                "rect",
                bx,
                by,
                branch_w,
                bh,
                fill="main",
                name=f"tree_branch_bg_{idx + 1}",
                background=True,
            )
            painter.text(
                bx + 0.06,
                by + 0.03,
                branch_w - 0.12,
                bh - 0.06,
                btxt,
                size=uniform_branch_pt,
                color="white",
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("branches"),
                slot=f"branch_{idx + 1}",
                name=f"tree_branch_txt_{idx + 1}",
                group="tree_branches",
            )

    if media:
        mx = ix + tree_w + 0.16
        nm = len(media)
        mgap = 0.14
        mh = (ih - mgap * (nm - 1)) / nm
        for idx, item in enumerate(media):
            my = iy + idx * (mh + mgap)
            _draw_media_slot(painter, mx, my, media_w, mh, item, idx, budgets.get("media"))

    return {"warnings": []}


@register_component("comparison_table")
def render_comparison_table(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render styled academic comparison table using theme palette."""
    params = component.get("params", {})
    headers = list(slot_data.get("headers", []))
    rows = list(slot_data.get("rows", []))

    n_cols = len(headers) if headers else (len(rows[0]) if rows else 0)
    n_rows = (1 if headers else 0) + len(rows)
    if n_cols == 0 or n_rows == 0:
        return {"warnings": ["comparison_table received empty headers/rows"]}

    tbl_shape = painter.slide.shapes.add_table(
        n_rows, n_cols, Inches(box["x"]), Inches(box["y"]), Inches(box["w"]), Inches(box["h"])
    )
    table = tbl_shape.table
    first_col_ratio = float(params.get("first_col_ratio", 0.28))
    if n_cols > 1:
        table.columns[0].width = Inches(box["w"] * first_col_ratio)
        other_w = box["w"] * (1.0 - first_col_ratio) / (n_cols - 1)
        for ci in range(1, n_cols):
            table.columns[ci].width = Inches(other_w)

    hdr_hex = painter.color("main")
    white_hex = painter.color("white")
    tint_hex = painter.color("bg_tint")
    surf_hex = painter.color("surface_light")
    dark_hex = painter.color("text_dark")
    family = painter.font("body")
    font_pt = painter.size(params.get("cell_size", "body"))

    def _style_cell(cell, text: str, bg_hex: str, fg_hex: str, bold: bool) -> None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(bg_hex)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = str(text)
        run.font.name = family
        run.font.size = Pt(font_pt)
        run.font.bold = bold
        run.font.color.rgb = RGBColor.from_string(fg_hex)

    r_offset = 0
    if headers:
        for ci, htxt in enumerate(headers):
            _style_cell(table.cell(0, ci), htxt, hdr_hex, white_hex, True)
        r_offset = 1

    for ri, row in enumerate(rows):
        bg = tint_hex if ri % 2 == 0 else surf_hex
        for ci in range(min(n_cols, len(row))):
            _style_cell(table.cell(r_offset + ri, ci), row[ci], bg, dark_hex, ci == 0)

    painter._record("comparison_table", box["x"], box["y"], box["w"], box["h"], background=False)
    return {"warnings": []}


@register_component("step_flow")
def render_step_flow(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render horizontal or vertical step/node flow connected by arrows."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    steps = list(slot_data.get("steps", []))
    if not steps:
        return {"warnings": []}

    orientation = params.get("orientation", "horizontal")
    n = len(steps)

    if orientation == "vertical":
        arrow_h = 0.20
        node_h = max(0.42, (box["h"] - arrow_h * (n - 1)) / n)
        displays = [
            f"{s.get('title', '')}\n{s.get('subtitle', '')}" if (isinstance(s, dict) and s.get("subtitle"))
            else (s.get("title", "") if isinstance(s, dict) else str(s))
            for s in steps
        ]
        uniform_vstep_pt = painter.uniform_font_size(
            displays, max(0.3, box["w"] - 0.16), max(0.25, node_h - 0.08), size=params.get("step_size", "body"), budget=budgets.get("steps")
        )
        for idx, display in enumerate(displays):
            ny = box["y"] + idx * (node_h + arrow_h)

            painter.shape(
                "round",
                box["x"],
                ny,
                box["w"],
                node_h,
                fill="white",
                line="main",
                line_w=0.75,
                radius=0.10,
                shadow={"color": "text_dark", "alpha": 0.06, "blur_pt": 14, "dist_pt": 2},
                name=f"vstep_bg_{idx + 1}",
                background=True,
            )
            painter.text(
                box["x"] + 0.08,
                ny + 0.04,
                max(0.3, box["w"] - 0.16),
                max(0.25, node_h - 0.08),
                display,
                size=uniform_vstep_pt,
                color="main",
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("steps"),
                slot=f"step_{idx + 1}",
                name=f"vstep_txt_{idx + 1}",
                group="vstep_items",
            )
            if idx < n - 1:
                aw = 0.24
                painter.shape(
                    "down_arrow",
                    box["x"] + (box["w"] - aw) / 2.0,
                    ny + node_h + 0.02,
                    aw,
                    arrow_h - 0.04,
                    gradient=[(0.0, "light", 0.2), (1.0, "main", 0.8)],
                    angle=90,
                    name=f"vstep_arrow_{idx + 1}",
                    background=True,
                )
        return {"warnings": []}

    # Horizontal step flow (supports optional media thumbnail above label)
    arrow_w = 0.24
    item_w = (box["w"] - arrow_w * (n - 1)) / n
    has_media = any(isinstance(s, dict) and ("media" in s or "image" in s) for s in steps)
    label_h = 0.44 if has_media else box["h"]
    media_h = max(0.3, box["h"] - label_h - 0.08) if has_media else 0.0

    for idx, step in enumerate(steps):
        sx = box["x"] + idx * (item_w + arrow_w)
        if isinstance(step, dict):
            label = step.get("label", step.get("title", ""))
            media_item = step.get("media") or step.get("image")
        else:
            label = str(step)
            media_item = None

        if has_media:
            _draw_media_slot(
                painter,
                sx,
                box["y"],
                item_w,
                media_h,
                media_item or label,
                idx,
                budgets.get("steps"),
            )
            ly = box["y"] + media_h + 0.08
            painter.text(
                sx,
                ly,
                item_w,
                label_h,
                label,
                size="body",
                color="warn",
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("steps"),
                slot=f"step_{idx + 1}",
                name=f"hstep_lbl_{idx + 1}",
            )
        else:
            painter.shape(
                "round",
                sx,
                box["y"],
                item_w,
                label_h,
                fill="main" if idx == n - 1 else "bg_tint",
                line="main",
                line_w=0.6,
                radius=0.08,
                name=f"hstep_box_{idx + 1}",
                background=True,
            )
            painter.text(
                sx + 0.08,
                box["y"] + 0.04,
                max(0.2, item_w - 0.16),
                max(0.2, label_h - 0.08),
                label,
                size=params.get("step_size", "body"),
                color="white" if idx == n - 1 else "text_dark",
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("steps"),
                slot=f"step_{idx + 1}",
                name=f"hstep_txt_{idx + 1}",
            )

        if idx < n - 1:
            ay = (box["y"] + media_h + 0.08 + (label_h - 0.22) / 2.0) if has_media else (box["y"] + (label_h - 0.22) / 2.0)
            painter.shape(
                "down_arrow",
                sx + item_w + 0.02,
                ay,
                arrow_w - 0.04,
                0.22,
                gradient=[(0.0, "light", 0.2), (1.0, "main", 0.8)],
                angle=0,
                rotation=-90,
                name=f"hstep_arrow_{idx + 1}",
                background=True,
            )

    return {"warnings": []}
