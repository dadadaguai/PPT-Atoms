"""Extended academic components extracted from PPT #2 (horizontal banner cover,
numbered callout rows, roadmap matrix, Gantt timeline, progress donut cards, and grid cards).
"""

from __future__ import annotations

from typing import Any

from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches

from . import register_component
from .panels import _draw_media_slot
from ..pptx_helpers import Painter


@register_component("banner_cover_hero")
def render_banner_cover_hero(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render full-width horizontal gradient band cover/closing hero (PPT #2 Slides 1 & 18)."""
    canvas = theme["canvas"]
    cw, ch = float(canvas["w_in"]), float(canvas["h_in"])
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    # Top-left kicker strip + top-right emblem placeholder
    kicker = slot_data.get("kicker")
    emblem = slot_data.get("emblem")
    if kicker:
        ky = ch * 0.078
        kh = ch * 0.066
        painter.shape(
            "rect",
            0.0,
            ky,
            cw * 0.65,
            kh,
            gradient=[(0.0, "bg_tint", 1.0), (0.85, "bg_tint", 0.5), (1.0, "bg_tint", 0.0)],
            angle=0,
            name="cover_top_strip",
            background=True,
        )
        painter.text(
            0.46,
            ky,
            cw * 0.60,
            kh,
            kicker,
            size=params.get("kicker_size", "pill"),
            color="main",
            font="display",
            bold=True,
            align="left",
            budget=budgets.get("kicker"),
            slot="kicker",
            name="cover_kicker_txt",
        )
    if emblem:
        painter.shape(
            "round",
            cw - 2.35,
            ch * 0.072,
            1.85,
            0.52,
            fill="surface_light",
            line="light",
            line_w=0.6,
            radius=0.20,
            name="cover_emblem_bg",
            background=True,
        )
        painter.text(
            cw - 2.30,
            ch * 0.072,
            1.75,
            0.52,
            emblem,
            size="caption",
            color="main",
            font="body",
            bold=True,
            align="center",
            budget=budgets.get("emblem"),
            slot="emblem",
            name="cover_emblem_txt",
            role="micro",
        )

    # Full-width horizontal gradient hero band
    band_y = ch * 0.198
    band_h = ch * 0.422
    painter.line(0.0, band_y - 0.05, cw, band_y - 0.05, color="mid", width_pt=1.2, name="hero_top_rule")
    painter.shape(
        "rect",
        0.0,
        band_y,
        cw,
        band_h,
        gradient=[(0.0, "deep", 1.0), (0.5, "main", 1.0), (1.0, "mid", 1.0)],
        angle=0,
        name="hero_main_band",
        background=True,
    )
    painter.shape(
        "rect",
        0.0,
        band_y + band_h,
        cw,
        0.08,
        fill="light",
        name="hero_bottom_accent",
        background=True,
    )

    title = slot_data.get("title", "")
    subtitle = slot_data.get("subtitle", "")
    if subtitle:
        painter.text(
            0.65,
            band_y + 0.22,
            cw - 1.30,
            band_h * 0.44,
            title,
            size=params.get("title_size", 50),
            color="white",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("title"),
            slot="title",
            name="banner_hero_title",
        )
        painter.shape(
            "rect",
            0.70,
            band_y + band_h * 0.57,
            cw - 1.40,
            band_h * 0.30,
            gradient=[(0.0, "deep", 0.0), (0.5, "mid", 0.55), (1.0, "deep", 0.0)],
            angle=0,
            name="subtitle_glow",
            background=True,
        )
        painter.text(
            0.75,
            band_y + band_h * 0.57,
            cw - 1.50,
            band_h * 0.30,
            subtitle,
            size=params.get("subtitle_size", 36),
            color="white",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("subtitle"),
            slot="subtitle",
            name="banner_hero_subtitle",
        )
    else:
        painter.text(
            0.65,
            band_y + 0.22,
            cw - 1.30,
            band_h - 0.44,
            title,
            size=params.get("title_size", 54),
            color="white",
            font="display",
            bold=True,
            align="center",
            line_spacing=1.18,
            budget=budgets.get("title"),
            slot="title",
            name="banner_hero_title",
        )

    # Presenter flanked by horizontal lines
    presenter = slot_data.get("presenter", "")
    if presenter:
        py = ch * 0.675
        pw = cw * 0.38
        px = (cw - pw) / 2.0
        painter.line(px - 1.10, py + 0.24, px - 0.10, py + 0.24, color="mid", width_pt=1.0, name="pres_line_l")
        painter.line(px + pw + 0.10, py + 0.24, px + pw + 1.10, py + 0.24, color="mid", width_pt=1.0, name="pres_line_r")
        painter.text(
            px,
            py,
            pw,
            0.48,
            presenter,
            size="lead",
            color="text_dark",
            font="body",
            bold=True,
            align="center",
            budget=budgets.get("presenter"),
            slot="presenter",
            name="banner_presenter",
        )

    # Stacked metadata lines (host, partner, date)
    meta_lines = list(slot_data.get("meta_lines", []))
    if meta_lines:
        start_y = ch * 0.748
        step_y = 0.46
        for idx, mline in enumerate(meta_lines[:3]):
            painter.text(
                cw * 0.16,
                start_y + idx * step_y,
                cw * 0.68,
                0.42,
                mline,
                size="pill",
                color="text_dark",
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("meta_lines"),
                slot=f"meta_{idx + 1}",
                name=f"banner_meta_{idx + 1}",
            )

    # Thin bottom bar
    painter.shape("rect", 0.0, ch - 0.08, cw, 0.08, fill="main", name="banner_bottom_bar", background=True)
    return {"warnings": []}


@register_component("numbered_callout_list")
def render_numbered_callout_list(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render card of stacked numbered chevron-badge rows (`01 ...`, `02 ...`)."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    items = list(slot_data.get("items", []))

    painter.shape(
        "round",
        box["x"],
        box["y"],
        box["w"],
        box["h"],
        fill="white",
        line="border_muted",
        line_w=0.6,
        radius=0.04,
        shadow={"color": "text_dark", "alpha": 0.06, "blur_pt": 14, "dist_pt": 2},
        name="num_list_bg",
        background=True,
    )
    if not items:
        return {"warnings": []}

    pad_y = 0.14 if box["h"] >= 3.0 else 0.10
    n = len(items)
    row_h = (box["h"] - 2 * pad_y) / n
    spacious = row_h >= 0.85
    badge_w = 0.58 if spacious else 0.44
    badge_h = min(0.44 if spacious else 0.32, row_h * 0.62)
    badge_sz = "body" if spacious else "caption"
    item_sz = params.get("item_size", "pill" if spacious else "body")
    item_budget = budgets.get("items")
    if spacious and item_budget:
        item_budget = {
            **item_budget,
            "max_chars": max(int(item_budget["max_chars"]), 110),
            "min_font_size_pt": max(12.0, float(item_budget.get("min_font_size_pt", 12.0))),
        }
    bx = box["x"] + (0.18 if spacious else 0.10)
    txt_x = bx + badge_w + (0.18 if spacious else 0.14)
    txt_w = max(0.5, box["x"] + box["w"] - txt_x - (0.20 if spacious else 0.14))
    uniform_item_pt = painter.uniform_font_size(
        items,
        txt_w,
        max(0.25, row_h - 0.08),
        size=item_sz,
        budget=item_budget,
        line_spacing=1.20,
    )

    for idx, text in enumerate(items):
        ry = box["y"] + pad_y + idx * row_h
        by = ry + (row_h - badge_h) / 2.0
        painter.shape(
            "round",
            bx,
            by,
            badge_w,
            badge_h,
            gradient=[(0.0, "main", 1.0), (1.0, "mid", 1.0)],
            angle=0,
            radius=0.18,
            name=f"num_badge_bg_{idx + 1}",
            background=True,
        )
        painter.text(
            bx,
            by,
            badge_w,
            badge_h,
            f"{idx + 1:02d}",
            size=badge_sz,
            color="white",
            font="numeral",
            bold=True,
            align="center",
            budget=budgets.get("badge"),
            slot=f"badge_{idx + 1}",
            name=f"num_badge_txt_{idx + 1}",
            group="num_badges",
            role="body" if spacious else "micro",
        )
        painter.text(
            txt_x,
            ry + 0.04,
            txt_w,
            max(0.25, row_h - 0.08),
            text,
            size=uniform_item_pt,
            color="text_dark",
            font="body",
            bold=not spacious,
            align="left",
            line_spacing=1.20,
            budget=item_budget,
            slot=f"item_{idx + 1}",
            name=f"num_item_txt_{idx + 1}",
            group="num_list_items",
        )
        if idx < n - 1:
            painter.line(
                box["x"] + 0.18,
                ry + row_h,
                box["x"] + box["w"] - 0.18,
                ry + row_h,
                color="border_muted",
                width_pt=0.6,
                name=f"num_div_{idx + 1}",
            )

    return {"warnings": []}


@register_component("roadmap_matrix")
def render_roadmap_matrix(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render Row-Header × Column-Pillar technical roadmap matrix (PPT #2 Slide 10)."""
    budgets = component.get("text_budget", {})
    row_labels = list(slot_data.get("row_labels", ["问题", "思路", "技术"]))
    columns = list(slot_data.get("columns", []))
    if not columns:
        return {"warnings": ["roadmap_matrix received empty columns"]}

    n_cols = len(columns)
    n_rows = len(row_labels)
    hdr_h = 0.48
    row_label_w = min(1.30, box["w"] * 0.115)
    col_gap = 0.28
    cols_area_w = box["w"] - row_label_w - 0.16
    col_w = (cols_area_w - col_gap * (n_cols - 1)) / n_cols

    body_y = box["y"] + hdr_h + 0.20
    body_h = box["h"] - hdr_h - 0.20
    row_gap = 0.22
    row_h = (body_h - row_gap * (n_rows - 1)) / n_rows

    # Left vertical row headers
    for ri, rlabel in enumerate(row_labels):
        ry = body_y + ri * (row_h + row_gap)
        painter.shape(
            "round",
            box["x"],
            ry + row_h * 0.08,
            row_label_w,
            row_h * 0.84,
            gradient=[(0.0, "bg_tint", 1.0), (1.0, "surface_light", 0.5)],
            angle=0,
            line="border_muted",
            line_w=0.6,
            radius=0.12,
            name=f"rm_row_bg_{ri + 1}",
            background=True,
        )
        painter.text(
            box["x"] + 0.04,
            ry + row_h * 0.08,
            row_label_w - 0.08,
            row_h * 0.84,
            rlabel,
            size="lead",
            color="warn" if ri == 0 else ("mid" if ri == 1 else "main"),
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("row_labels"),
            slot=f"row_label_{ri + 1}",
            name=f"rm_row_txt_{ri + 1}",
        )

    # Top divider line under pillar badges
    painter.line(
        box["x"] + row_label_w + 0.16,
        box["y"] + hdr_h + 0.06,
        box["x"] + box["w"],
        box["y"] + hdr_h + 0.06,
        color="light",
        width_pt=1.5,
        name="rm_top_divider",
    )

    for ci, col in enumerate(columns):
        cx = box["x"] + row_label_w + 0.16 + ci * (col_w + col_gap)
        # Pillar container shell
        painter.shape(
            "round",
            cx,
            body_y - 0.06,
            col_w,
            body_h + 0.06,
            fill="white",
            line="border_muted",
            line_w=0.5,
            radius=0.02,
            shadow={"color": "text_dark", "alpha": 0.05, "blur_pt": 14, "dist_pt": 2},
            name=f"rm_col_bg_{ci + 1}",
            background=True,
        )
        # Pillar header pill
        pw = min(2.0, col_w * 0.62)
        painter.shape(
            "round",
            cx + (col_w - pw) / 2.0,
            box["y"],
            pw,
            hdr_h,
            fill="bg_tint",
            line="main",
            line_w=0.8,
            radius=0.22,
            name=f"rm_col_hdr_bg_{ci + 1}",
            background=True,
        )
        painter.text(
            cx + (col_w - pw) / 2.0,
            box["y"],
            pw,
            hdr_h,
            col.get("title", ""),
            size="pill",
            color="main",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("col_title"),
            slot=f"col_title_{ci + 1}",
            name=f"rm_col_hdr_txt_{ci + 1}",
        )

        cells = list(col.get("cells", []))
        for ri in range(min(n_rows, len(cells))):
            cy = body_y + ri * (row_h + row_gap)
            cell_txt = cells[ri]
            if ri == 0:
                fill_kw = {"fill": "warn"}
                txt_col = "white"
            elif ri == n_rows - 1:
                fill_kw = {"fill": "main"}
                txt_col = "white"
            else:
                fill_kw = {"gradient": [(0.0, "bg_tint", 0.7), (1.0, "white", 1.0)], "angle": 90, "line": "light", "line_w": 0.8}
                txt_col = "text_dark"

            painter.shape(
                "round",
                cx + 0.08,
                cy,
                col_w - 0.16,
                row_h,
                radius=0.04,
                name=f"rm_cell_bg_{ci + 1}_{ri + 1}",
                background=True,
                **fill_kw,
            )
            painter.text(
                cx + 0.14,
                cy + 0.04,
                col_w - 0.28,
                row_h - 0.08,
                cell_txt,
                size="body",
                color=txt_col,
                font="body",
                bold=(ri != 1),
                align="left" if ri == 1 else "center",
                budget=budgets.get("cells"),
                slot=f"cell_{ci + 1}_{ri + 1}",
                name=f"rm_cell_txt_{ci + 1}_{ri + 1}",
            )
            if ri < n_rows - 1:
                painter.shape(
                    "triangle",
                    cx + col_w / 2.0 - 0.10,
                    cy + row_h + 0.05,
                    0.20,
                    0.11,
                    fill="main",
                    flip_v=True,
                    name=f"rm_tri_{ci + 1}_{ri + 1}",
                    background=True,
                )

    return {"warnings": []}


@register_component("gantt_timeline")
def render_gantt_timeline(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render Quarter/Period Gantt timeline with staggered task cards (PPT #2 Slide 14 left)."""
    budgets = component.get("text_budget", {})
    groups = list(slot_data.get("groups", []))
    periods = list(slot_data.get("periods", []))
    tasks = list(slot_data.get("tasks", []))
    if not periods:
        return {"warnings": ["gantt_timeline received empty periods"]}

    n_cols = len(periods)
    grp_h = 0.36
    hdr_h = 0.96
    col_gap = 0.06
    col_w = (box["w"] - col_gap * (n_cols - 1)) / n_cols

    # Group bracket labels
    for gi, grp in enumerate(groups):
        s_idx = int(grp.get("start_col", 0))
        e_idx = int(grp.get("end_col", s_idx))
        gx = box["x"] + s_idx * (col_w + col_gap)
        gw = (e_idx - s_idx + 1) * col_w + (e_idx - s_idx) * col_gap
        painter.line(gx + 0.04, box["y"] + grp_h * 0.5, gx + gw - 0.04, box["y"] + grp_h * 0.5, color="light", width_pt=1.0, name=f"gt_grp_line_{gi + 1}")
        painter.shape("rect", gx + gw * 0.30, box["y"] + 0.04, gw * 0.40, grp_h - 0.08, fill="white", name=f"gt_grp_mask_{gi + 1}", background=True)
        painter.text(
            gx + gw * 0.25,
            box["y"],
            gw * 0.50,
            grp_h,
            grp.get("label", ""),
            size="body",
            color="main",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("groups"),
            slot=f"group_{gi + 1}",
            name=f"gt_grp_txt_{gi + 1}",
        )

    # Period header tiles + vertical dashed guide lines
    hdr_y = box["y"] + grp_h + 0.04
    grid_bottom = box["y"] + box["h"]
    for ci, per in enumerate(periods):
        cx = box["x"] + ci * (col_w + col_gap)
        active = bool(per.get("active", ci >= n_cols // 2))
        painter.shape(
            "rect",
            cx,
            hdr_y,
            col_w,
            hdr_h,
            fill="main" if active else "bg_tint",
            name=f"gt_per_bg_{ci + 1}",
            background=True,
        )
        painter.text(
            cx + 0.04,
            hdr_y + 0.12,
            col_w - 0.08,
            0.30,
            per.get("super", ""),
            size="caption",
            color="white" if active else "main",
            font="body",
            bold=True,
            align="center",
            budget=budgets.get("periods"),
            slot=f"per_super_{ci + 1}",
            name=f"gt_per_sup_{ci + 1}",
            role="micro",
        )
        painter.text(
            cx + 0.04,
            hdr_y + 0.44,
            col_w - 0.08,
            0.40,
            per.get("label", ""),
            size="pill",
            color="white" if active else "main",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("periods"),
            slot=f"per_lbl_{ci + 1}",
            name=f"gt_per_lbl_{ci + 1}",
        )
        if ci < n_cols - 1:
            lx = cx + col_w + col_gap / 2.0
            painter.line(lx, hdr_y, lx, grid_bottom, color="border_muted", width_pt=0.6, dash="dash", name=f"gt_grid_{ci + 1}")

    # Task bars across rows
    rows_y = hdr_y + hdr_h + 0.16
    rows_h = grid_bottom - rows_y
    max_row = max([int(t.get("row", 0)) for t in tasks], default=0) + 1
    row_gap = 0.14
    task_h = min(1.05, (rows_h - row_gap * max(max_row - 1, 0)) / max(max_row, 1))

    for ti, task in enumerate(tasks):
        r = int(task.get("row", ti % max_row))
        sc = float(task.get("start_col", 0))
        sp = float(task.get("span_cols", 1.5))
        tx = box["x"] + sc * (col_w + col_gap)
        tw = sp * col_w + max(0.0, sp - 1.0) * col_gap
        ty = rows_y + r * (task_h + row_gap)
        active = bool(task.get("active", sc >= n_cols / 2.0 - 0.5))

        painter.shape(
            "round",
            tx,
            ty,
            tw,
            task_h,
            fill="main" if active else "surface_light",
            line=None if active else "light",
            line_w=0.6,
            radius=0.05,
            name=f"gt_task_bg_{ti + 1}",
            background=True,
        )
        painter.text(
            tx + 0.08,
            ty + 0.05,
            max(0.3, tw - 0.16),
            0.28,
            task.get("date", ""),
            size="caption",
            color="highlight_on_dark" if active else "main",
            font="body",
            bold=True,
            align="left",
            budget=budgets.get("task_date"),
            slot=f"task_date_{ti + 1}",
            name=f"gt_task_dt_{ti + 1}",
            role="micro",
        )
        painter.text(
            tx + 0.08,
            ty + 0.34,
            max(0.3, tw - 0.16),
            max(0.25, task_h - 0.38),
            task.get("title", ""),
            size="caption",
            color="white" if active else "text_dark",
            font="body",
            bold=False,
            align="left",
            anchor="top",
            budget=budgets.get("task_title"),
            slot=f"task_title_{ti + 1}",
            name=f"gt_task_tt_{ti + 1}",
            role="micro",
        )

    return {"warnings": []}


@register_component("progress_cards")
def render_progress_cards(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render header banner + stacked milestone cards with progress donut ring (PPT #2 Slide 14 right)."""
    budgets = component.get("text_budget", {})
    hdr = slot_data.get("header", "重点推进项目")
    super_lbl = slot_data.get("super_label", "规划中")
    items = list(slot_data.get("items", []))

    hdr_h = min(0.96, box["h"] * 0.20)
    painter.shape("rect", box["x"], box["y"], box["w"], hdr_h, fill="main", name="pc_hdr_bg", background=True)
    painter.text(box["x"] + 0.1, box["y"] + 0.10, box["w"] - 0.2, 0.28, super_lbl, size="caption", color="white", font="body", bold=True, align="center", budget=budgets.get("header"), slot="super_label", name="pc_sup_txt", role="micro")
    painter.text(box["x"] + 0.1, box["y"] + 0.40, box["w"] - 0.2, hdr_h - 0.46, hdr, size="pill", color="white", font="display", bold=True, align="center", budget=budgets.get("header"), slot="header", name="pc_hdr_txt")

    if not items:
        return {"warnings": []}

    body_y = box["y"] + hdr_h + 0.16
    body_h = box["h"] - hdr_h - 0.16
    n = len(items)
    gap = 0.16
    card_h = (body_h - gap * (n - 1)) / n

    ring_outer_hex = painter.color("main")
    ring_track_hex = painter.color("bg_tint")

    for idx, item in enumerate(items):
        cy = body_y + idx * (card_h + gap)
        painter.shape(
            "round",
            box["x"],
            cy,
            box["w"],
            card_h,
            fill="surface_light",
            line="border_muted",
            line_w=0.6,
            radius=0.05,
            name=f"pc_card_bg_{idx + 1}",
            background=True,
        )
        ring_d = min(card_h * 0.72, box["w"] * 0.28)
        media_w = max(0.6, box["w"] - ring_d - 0.42)
        _draw_media_slot(
            painter,
            box["x"] + 0.12,
            cy + 0.12,
            media_w,
            card_h - 0.24,
            item.get("media", item.get("label", f"项目 {idx + 1}")),
            idx,
            budgets.get("items"),
        )

        # Progress donut ring using native DONUT + arc progress indicator
        rx = box["x"] + box["w"] - ring_d - 0.14
        ry = cy + (card_h - ring_d) / 2.0
        pct = max(0, min(100, int(item.get("percent", 50))))

        track = painter.slide.shapes.add_shape(MSO_SHAPE.DONUT, Inches(rx), Inches(ry), Inches(ring_d), Inches(ring_d))
        track.adjustments[0] = 0.16
        track.fill.solid()
        track.fill.fore_color.rgb = RGBColor.from_string(ring_track_hex)
        track.line.fill.background()
        painter._record(f"pc_ring_track_{idx + 1}", rx, ry, ring_d, ring_d, background=True)

        arc = painter.slide.shapes.add_shape(MSO_SHAPE.BLOCK_ARC, Inches(rx), Inches(ry), Inches(ring_d), Inches(ring_d))
        arc.adjustments[0] = -90.0
        arc.adjustments[1] = -90.0 + 3.6 * pct
        arc.adjustments[2] = 0.16
        arc.fill.solid()
        arc.fill.fore_color.rgb = RGBColor.from_string(ring_outer_hex)
        arc.line.fill.background()
        painter._record(f"pc_ring_arc_{idx + 1}", rx, ry, ring_d, ring_d, background=True)

        painter.text(
            rx + ring_d * 0.12,
            ry + ring_d * 0.24,
            ring_d * 0.76,
            ring_d * 0.52,
            f"{pct}%",
            size="caption",
            color="main",
            font="numeral",
            bold=True,
            align="center",
            budget=budgets.get("percent"),
            slot=f"percent_{idx + 1}",
            name=f"pc_pct_txt_{idx + 1}",
            role="micro",
        )

    return {"warnings": []}


@register_component("grid_cards")
def render_grid_cards(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render titled panel containing multi-column matrix of rounded cards (PPT #2 Slide 15 right)."""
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
        radius=0.03,
        shadow={"color": "text_dark", "alpha": 0.06, "blur_pt": 14, "dist_pt": 2},
        name="gc_outer_bg",
        background=True,
    )

    pad = 0.16
    ix, iy = box["x"] + pad, box["y"] + pad
    iw = box["w"] - 2 * pad
    cur_y = iy

    title = slot_data.get("title")
    if title:
        painter.text(ix, cur_y, iw, 0.36, title, size="pill", color="main", font="display", bold=True, align="center", budget=budgets.get("title"), slot="title", name="gc_title")
        cur_y += 0.38

    subtitle = slot_data.get("subtitle")
    if subtitle:
        painter.text(ix, cur_y, iw, 0.32, subtitle, size="body", color="text_dark", font="body", bold=True, align="left", bullet="arrow", budget=budgets.get("subtitle"), slot="subtitle", name="gc_subtitle")
        cur_y += 0.38

    columns = list(slot_data.get("columns", []))
    if not columns:
        return {"warnings": []}

    n_cols = len(columns)
    col_gap = 0.18
    col_w = (iw - col_gap * (n_cols - 1)) / n_cols
    hdr_h = 0.44
    cards_y = cur_y + hdr_h + 0.14
    cards_h = box["y"] + box["h"] - pad - cards_y

    all_gc_hdrs = [c.get("header", "") for c in columns]
    uniform_gc_hdr = painter.uniform_font_size(all_gc_hdrs, col_w - 0.12, hdr_h, size="body", budget=budgets.get("col_header"))
    all_gc_items = [lbl for c in columns for lbl in c.get("items", [])]
    max_gc_rows = max((len(c.get("items", [])) for c in columns), default=1)
    min_gc_rh = (cards_h - 0.12 * max(max_gc_rows - 1, 0)) / max(max_gc_rows, 1)
    uniform_gc_item = painter.uniform_font_size(all_gc_items, col_w - 0.16, max(0.24, min_gc_rh - 0.06), size="body", budget=budgets.get("items")) if all_gc_items else painter.size("body")

    for ci, col in enumerate(columns):
        cx = ix + ci * (col_w + col_gap)
        painter.shape(
            "round",
            cx,
            cur_y,
            col_w,
            hdr_h,
            fill="main" if ci % 2 == 0 else "mid",
            radius=0.10,
            name=f"gc_col_hdr_bg_{ci + 1}",
            background=True,
        )
        painter.text(
            cx + 0.06,
            cur_y,
            col_w - 0.12,
            hdr_h,
            col.get("header", ""),
            size=uniform_gc_hdr,
            color="white",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("col_header"),
            slot=f"col_header_{ci + 1}",
            name=f"gc_col_hdr_txt_{ci + 1}",
            group="gc_headers",
        )

        items = list(col.get("items", []))
        if items:
            nr = len(items)
            rgap = 0.12
            rh = (cards_h - rgap * (nr - 1)) / nr
            for ri, label in enumerate(items):
                ry = cards_y + ri * (rh + rgap)
                painter.shape(
                    "round",
                    cx,
                    ry,
                    col_w,
                    rh,
                    fill="bg_tint" if (ri + ci) % 2 == 0 else "surface_light",
                    line="light",
                    line_w=0.6,
                    radius=0.10,
                    name=f"gc_item_bg_{ci + 1}_{ri + 1}",
                    background=True,
                )
                painter.text(
                    cx + 0.08,
                    ry + 0.03,
                    col_w - 0.16,
                    rh - 0.06,
                    label,
                    size=uniform_gc_item,
                    color="text_dark",
                    font="body",
                    bold=True,
                    align="center",
                    budget=budgets.get("items"),
                    slot=f"item_{ci + 1}_{ri + 1}",
                    name=f"gc_item_txt_{ci + 1}_{ri + 1}",
                    group="gc_items",
                )

    return {"warnings": []}
