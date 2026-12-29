"""Universal data/metric grid, milestone timeline, and consulting comparison components."""

from __future__ import annotations

import math
from typing import Any

from . import register_component
from .panels import _draw_media_slot
from ..pptx_helpers import Painter


@register_component("kpi_grid")
def render_kpi_grid(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render an N-column big-number KPI grid card with optional top header bar."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    metrics = list(slot_data.get("metrics", []))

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
        name="kpi_card_bg",
        background=True,
    )

    cur_y = box["y"]
    header = slot_data.get("header")
    if header:
        hh = min(0.48, box["h"] * 0.22)
        painter.shape(
            "round_top",
            box["x"],
            cur_y,
            box["w"],
            hh,
            fill="main",
            radius=0.06,
            name="kpi_hdr_bg",
            background=True,
        )
        painter.text(
            box["x"] + 0.10,
            cur_y,
            box["w"] - 0.20,
            hh,
            header,
            size="pill",
            color="white",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("header"),
            slot="header",
            name="kpi_hdr_txt",
        )
        cur_y += hh + 0.08
    else:
        cur_y += 0.12

    if not metrics:
        return {"warnings": []}

    cols = int(params.get("cols", 2 if len(metrics) >= 2 else 1))
    rows = max(1, math.ceil(len(metrics) / cols))
    pad_x = 0.14
    avail_w = box["w"] - 2 * pad_x
    avail_h = box["y"] + box["h"] - 0.12 - cur_y
    gap_x, gap_y = 0.12, 0.10
    cw = (avail_w - gap_x * (cols - 1)) / cols
    ch = (avail_h - gap_y * (rows - 1)) / rows

    val_h_all = min(0.76, ch * 0.46)
    lbl_h_all = min(0.86, ch * 0.42)
    lbl_base_sz = "body" if (ch >= 1.25 and cw >= 1.65) else "caption"
    val_base_sz = params.get("value_size", 24 if (ch >= 1.35 and cw >= 1.65) else "lead")
    uniform_val_pt = painter.uniform_font_size(
        [str(m.get("value", "")) for m in metrics],
        cw - 0.10,
        val_h_all,
        size=val_base_sz,
        budget=budgets.get("value"),
    )
    uniform_lbl_pt = painter.uniform_font_size(
        [str(m.get("label", "")) for m in metrics],
        cw - 0.10,
        lbl_h_all,
        size=lbl_base_sz,
        budget=budgets.get("label"),
    )

    for idx, m in enumerate(metrics):
        r, c = divmod(idx, cols)
        mx = box["x"] + pad_x + c * (cw + gap_x)
        my = cur_y + r * (ch + gap_y)
        painter.shape(
            "round",
            mx,
            my,
            cw,
            ch,
            fill="bg_tint",
            line="light",
            line_w=0.5,
            radius=0.06,
            name=f"kpi_cell_bg_{idx + 1}",
            background=True,
        )
        pair_gap = min(0.06, max(0.02, ch * 0.04))
        pair_h = val_h_all + lbl_h_all + pair_gap
        vy = my + (ch - pair_h) / 2.0
        ly = vy + val_h_all + pair_gap
        painter.text(
            mx + 0.05,
            vy,
            cw - 0.10,
            val_h_all,
            str(m.get("value", "")),
            size=uniform_val_pt,
            color="warn" if m.get("highlight", False) else "main",
            font="numeral",
            bold=True,
            align="center",
            anchor="bottom",
            budget=budgets.get("value"),
            slot=f"value_{idx + 1}",
            name=f"kpi_val_{idx + 1}",
            group="kpi_values",
            role="numeral",
        )
        painter.text(
            mx + 0.05,
            ly,
            cw - 0.10,
            lbl_h_all,
            str(m.get("label", "")),
            size=uniform_lbl_pt,
            color="text_dark",
            font="body",
            bold=True,
            align="center",
            anchor="top",
            budget=budgets.get("label"),
            slot=f"label_{idx + 1}",
            name=f"kpi_lbl_{idx + 1}",
            group="kpi_labels",
            role="body" if lbl_base_sz == "body" else "micro",
        )

    return {"warnings": []}


@register_component("timeline_milestones")
def render_timeline_milestones(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render N-column horizontal milestone cards with year tags and optional bottom KPI pills."""
    budgets = component.get("text_budget", {})
    milestones = list(slot_data.get("milestones", []))
    kpis = list(slot_data.get("bottom_kpis", []))

    kpi_h = 0.72 if kpis else 0.0
    body_h = box["h"] - (kpi_h + 0.18 if kpis else 0.0)

    if milestones:
        n = len(milestones)
        gap = 0.24
        col_w = (box["w"] - gap * (n - 1)) / n
        img_h = body_h * 0.54
        year_h = 0.36
        title_h = max(0.45, body_h - img_h - year_h - 0.24)
        uniform_yr_pt = painter.uniform_font_size(
            [ms.get("period", "") for ms in milestones], col_w - 0.12, year_h, size="body", budget=budgets.get("period")
        )
        uniform_ttl_pt = painter.uniform_font_size(
            [ms.get("title", "") for ms in milestones], col_w - 0.16, title_h - 0.08, size="body", budget=budgets.get("title")
        )

        for idx, ms in enumerate(milestones):
            mx = box["x"] + idx * (col_w + gap)
            _draw_media_slot(
                painter,
                mx,
                box["y"],
                col_w,
                img_h,
                ms.get("media", ms.get("title", f"阶段图 {idx + 1}")),
                idx,
                budgets.get("title"),
            )
            yy = box["y"] + img_h + 0.10
            painter.shape("rect", mx, yy, col_w, year_h, fill="bg_tint", line="light", line_w=0.5, name=f"tm_yr_bg_{idx + 1}", background=True)
            painter.text(mx + 0.06, yy, col_w - 0.12, year_h, ms.get("period", ""), size=uniform_yr_pt, color="main", font="numeral", bold=True, align="center", budget=budgets.get("period"), slot=f"period_{idx + 1}", name=f"tm_yr_txt_{idx + 1}", group="tm_periods")

            if idx < n - 1:
                painter.shape("triangle", mx + col_w + 0.04, yy + 0.08, 0.16, 0.20, fill="main", rotation=90, name=f"tm_arr_{idx + 1}", background=True)

            ty = yy + year_h + 0.10
            painter.shape("round", mx, ty, col_w, title_h, fill="white", line="main", line_w=0.75, radius=0.14, name=f"tm_ttl_bg_{idx + 1}", background=True)
            painter.text(mx + 0.08, ty + 0.04, col_w - 0.16, title_h - 0.08, ms.get("title", ""), size=uniform_ttl_pt, color="text_dark", font="body", bold=True, align="center", budget=budgets.get("title"), slot=f"title_{idx + 1}", name=f"tm_ttl_txt_{idx + 1}", group="tm_titles")

    if kpis:
        ky = box["y"] + box["h"] - kpi_h
        nk = len(kpis)
        kgap = 0.22
        kw = (box["w"] - kgap * (nk - 1)) / nk
        uniform_kpi_pt = painter.uniform_font_size(
            kpis, kw - 0.24, kpi_h - 0.08, size="lead", budget=budgets.get("bottom_kpis")
        )
        for idx, k in enumerate(kpis):
            kx = box["x"] + idx * (kw + kgap)
            painter.shape("round", kx, ky, kw, kpi_h, fill="main", radius=0.12, name=f"tm_kpi_bg_{idx + 1}", background=True)
            painter.text(kx + 0.12, ky + 0.04, kw - 0.24, kpi_h - 0.08, k, size=uniform_kpi_pt, color="white", highlight="highlight_on_dark", font="display", bold=True, align="center", budget=budgets.get("bottom_kpis"), slot=f"kpi_{idx + 1}", name=f"tm_kpi_txt_{idx + 1}", group="tm_kpis")

    return {"warnings": []}


@register_component("arrow_pair_rows")
def render_arrow_pair_rows(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render N rows of `[Left Card] -> [Right Card]` pairs (problem->trend / question->action)."""
    budgets = component.get("text_budget", {})
    rows = list(slot_data.get("rows", []))
    if not rows:
        return {"warnings": []}

    n = len(rows)
    gap_y = 0.20
    row_h = (box["h"] - gap_y * (n - 1)) / n
    arrow_w = 0.56
    card_w = (box["w"] - arrow_w) / 2.0

    all_titles, all_bodies, body_hs = [], [], []
    for row in rows:
        for col_key in ("left", "right"):
            item = row.get(col_key, {})
            ttl = item.get("title", "") if isinstance(item, dict) else ""
            bdy = item.get("body", str(item)) if isinstance(item, dict) else str(item)
            if ttl:
                all_titles.append(ttl)
            all_bodies.append(bdy)
            body_hs.append(max(0.3, row_h - (0.50 if ttl else 0.14)))
    uniform_ttl_pt = painter.uniform_font_size(all_titles, card_w - 0.28, 0.34, size="body", budget=budgets.get("title")) if all_titles else painter.size("body")
    uniform_body_pt = painter.uniform_font_size(all_bodies, card_w - 0.28, body_hs, size="body", budget=budgets.get("body"))

    for idx, row in enumerate(rows):
        ry = box["y"] + idx * (row_h + gap_y)
        for side, col_key, fill_bg, title_col in [
            (0.0, "left", "surface_light", "main"),
            (card_w + arrow_w, "right", "bg_tint", "main"),
        ]:
            cx = box["x"] + side
            item = row.get(col_key, {})
            title = item.get("title", "") if isinstance(item, dict) else ""
            body = item.get("body", str(item)) if isinstance(item, dict) else str(item)

            painter.shape("round", cx, ry, card_w, row_h, fill=fill_bg, line="border_muted", line_w=0.6, radius=0.05, name=f"apr_{col_key}_bg_{idx + 1}", background=True)
            cur_y = ry + 0.08
            if title:
                painter.text(cx + 0.14, cur_y, card_w - 0.28, 0.34, title, size=uniform_ttl_pt, color=title_col, font="display", bold=True, align="left", budget=budgets.get("title"), slot=f"{col_key}_title_{idx + 1}", name=f"apr_{col_key}_ttl_{idx + 1}", group="apr_titles")
                cur_y += 0.36
            painter.text(cx + 0.14, cur_y, card_w - 0.28, max(0.3, ry + row_h - cur_y - 0.06), body, size=uniform_body_pt, color="text_dark", font="body", bold=False, align="left", anchor="top", budget=budgets.get("body"), slot=f"{col_key}_body_{idx + 1}", name=f"apr_{col_key}_body_{idx + 1}", group="apr_bodies")

        ax = box["x"] + card_w + 0.10
        ay = ry + (row_h - 0.28) / 2.0
        painter.shape("down_arrow", ax, ay, arrow_w - 0.20, 0.28, fill="main", rotation=-90, name=f"apr_arr_{idx + 1}", background=True)

    return {"warnings": []}


@register_component("exhibit_wall")
def render_exhibit_wall(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render an N×M framed exhibit/certificate gallery wall with optional bottom summary banner."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    items = list(slot_data.get("items", []))
    summary = slot_data.get("summary")

    sum_h = 0.56 if summary else 0.0
    grid_h = box["h"] - (sum_h + 0.18 if summary else 0.0)

    if items:
        cols = int(params.get("cols", min(5, max(2, len(items)))))
        rows = max(1, math.ceil(len(items) / cols))
        gap_x, gap_y = 0.18, 0.18
        cw = (box["w"] - gap_x * (cols - 1)) / cols
        ch = (grid_h - gap_y * (rows - 1)) / rows
        for idx, item in enumerate(items):
            r, c = divmod(idx, cols)
            ix = box["x"] + c * (cw + gap_x)
            iy = box["y"] + r * (ch + gap_y)
            painter.shape("round", ix, iy, cw, ch, fill="white", line="border_muted", line_w=0.6, radius=0.04, shadow={"color": "text_dark", "alpha": 0.06, "blur_pt": 12, "dist_pt": 2}, name=f"ew_frame_{idx + 1}", background=True)
            _draw_media_slot(painter, ix + 0.08, iy + 0.08, cw - 0.16, ch - 0.16, item, idx, budgets.get("items"))

    if summary:
        sy = box["y"] + box["h"] - sum_h
        sw = min(box["w"], box["w"] * 0.45)
        sx = box["x"] + (box["w"] - sw) / 2.0
        painter.shape("round", sx, sy, sw, sum_h, fill="main", radius=0.14, name="ew_sum_bg", background=True)
        painter.text(sx + 0.12, sy + 0.04, sw - 0.24, sum_h - 0.08, summary, size="pill", color="white", font="display", bold=True, align="center", budget=budgets.get("summary"), slot="summary", name="ew_sum_txt")

    return {"warnings": []}


@register_component("pros_cons_split")
def render_pros_cons_split(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render Pros vs Cons / Advantages vs Challenges split with optional center figure."""
    budgets = component.get("text_budget", {})
    left_hdr = slot_data.get("left_header", "优势")
    right_hdr = slot_data.get("right_header", "挑战")
    left_items = list(slot_data.get("left_items", []))
    right_items = list(slot_data.get("right_items", []))
    center_media = slot_data.get("center_media")

    hdr_h = 0.54
    center_w = box["w"] * 0.26 if center_media else 0.0
    col_gap = 0.22 if center_media else 0.36
    side_w = (box["w"] - center_w - col_gap * (2 if center_media else 1)) / 2.0

    # Headers
    painter.shape("round", box["x"], box["y"], side_w, hdr_h, fill="main", radius=0.06, name="pc_lhdr_bg", background=True)
    painter.text(box["x"] + 0.1, box["y"], side_w - 0.2, hdr_h, left_hdr, size="lead", color="white", font="display", bold=True, align="center", budget=budgets.get("header"), slot="left_header", name="pc_lhdr_txt")

    rx = box["x"] + side_w + col_gap + (center_w + col_gap if center_media else 0.0)
    painter.shape("round", rx, box["y"], side_w, hdr_h, fill="surface_light", line="border_muted", line_w=0.6, radius=0.06, name="pc_rhdr_bg", background=True)
    painter.text(rx + 0.1, box["y"], side_w - 0.2, hdr_h, right_hdr, size="lead", color="text_mid", font="display", bold=True, align="center", budget=budgets.get("header"), slot="right_header", name="pc_rhdr_txt")

    body_y = box["y"] + hdr_h + 0.20
    body_h = box["h"] - hdr_h - 0.20
    compact_stack = side_w < 4.2
    pill_w = min(1.85, side_w * 0.36)
    ttl_h_compact = 0.34

    all_pc_titles, all_pc_bodies, pc_body_ws, pc_body_hs = [], [], [], []
    for side_items in (left_items, right_items):
        if not side_items:
            continue
        ih_s = (body_h - 0.16 * (len(side_items) - 1)) / len(side_items)
        for it in side_items:
            ttl = it.get("title", "") if isinstance(it, dict) else ""
            dsc = it.get("body", str(it)) if isinstance(it, dict) else str(it)
            if ttl:
                all_pc_titles.append(ttl)
            all_pc_bodies.append(dsc)
            if ttl and compact_stack:
                pc_body_ws.append(side_w - 0.24)
                pc_body_hs.append(max(0.32, ih_s - ttl_h_compact - 0.10))
            else:
                pc_body_ws.append((side_w - pill_w - 0.18) if ttl else (side_w - 0.24))
                pc_body_hs.append(ih_s - 0.08)
    uniform_pc_ttl = painter.uniform_font_size(
        all_pc_titles,
        (side_w - 0.24) if compact_stack else (pill_w - 0.08),
        ttl_h_compact if compact_stack else (min(pc_body_hs or [0.5]) + 0.08),
        size="body",
        budget=budgets.get("title"),
    ) if all_pc_titles else painter.size("body")
    uniform_pc_body = painter.uniform_font_size(all_pc_bodies, pc_body_ws, pc_body_hs, size="body", budget=budgets.get("body")) if all_pc_bodies else painter.size("body")

    def _draw_stack(sx: float, items: list[Any], is_left: bool) -> None:
        if not items:
            return
        n = len(items)
        gap = 0.16
        ih = (body_h - gap * (n - 1)) / n
        for idx, it in enumerate(items):
            iy = body_y + idx * (ih + gap)
            title = it.get("title", "") if isinstance(it, dict) else ""
            desc = it.get("body", str(it)) if isinstance(it, dict) else str(it)

            painter.shape("round", sx, iy, side_w, ih, fill="bg_tint" if is_left else "surface_light", line="light" if is_left else "border_muted", line_w=0.6, radius=0.05, name=f"pc_{'l' if is_left else 'r'}_bg_{idx + 1}", background=True)
            if title and compact_stack:
                painter.shape("rect", sx, iy, 0.08, ih, fill="main" if is_left else "deep", name=f"pc_{'l' if is_left else 'r'}_bar_{idx + 1}", background=True)
                painter.text(sx + 0.16, iy + 0.06, side_w - 0.24, ttl_h_compact, title, size=uniform_pc_ttl, color="main" if is_left else "deep", font="display", bold=True, align="left", anchor="middle", budget=budgets.get("title"), slot=f"{'l' if is_left else 'r'}_title_{idx + 1}", name=f"pc_{'l' if is_left else 'r'}_ptxt_{idx + 1}", group="pc_titles")
                painter.text(sx + 0.16, iy + ttl_h_compact + 0.06, side_w - 0.24, max(0.30, ih - ttl_h_compact - 0.12), desc, size=uniform_pc_body, color="text_dark", font="body", bold=False, align="left", anchor="top", budget=budgets.get("body"), slot=f"{'l' if is_left else 'r'}_body_{idx + 1}", name=f"pc_{'l' if is_left else 'r'}_btxt_{idx + 1}", group="pc_bodies")
            elif title:
                painter.shape("round", sx, iy, pill_w, ih, fill="main" if is_left else "deep", radius=0.05, name=f"pc_{'l' if is_left else 'r'}_pill_{idx + 1}", background=True)
                painter.text(sx + 0.04, iy, pill_w - 0.08, ih, title, size=uniform_pc_ttl, color="white", font="display", bold=True, align="center", budget=budgets.get("title"), slot=f"{'l' if is_left else 'r'}_title_{idx + 1}", name=f"pc_{'l' if is_left else 'r'}_ptxt_{idx + 1}", group="pc_titles")
                dx, dw = sx + pill_w + 0.10, side_w - pill_w - 0.18
                painter.text(dx, iy + 0.04, dw, ih - 0.08, desc, size=uniform_pc_body, color="text_dark", font="body", bold=False, align="left", anchor="middle", budget=budgets.get("body"), slot=f"{'l' if is_left else 'r'}_body_{idx + 1}", name=f"pc_{'l' if is_left else 'r'}_btxt_{idx + 1}", group="pc_bodies")
            else:
                dx, dw = sx + 0.12, side_w - 0.24
                painter.text(dx, iy + 0.04, dw, ih - 0.08, desc, size=uniform_pc_body, color="text_dark", font="body", bold=False, align="left", anchor="middle", budget=budgets.get("body"), slot=f"{'l' if is_left else 'r'}_body_{idx + 1}", name=f"pc_{'l' if is_left else 'r'}_btxt_{idx + 1}", group="pc_bodies")

    _draw_stack(box["x"], left_items, True)
    _draw_stack(rx, right_items, False)

    if center_media:
        cx = box["x"] + side_w + col_gap
        cy = box["y"] + (box["h"] - center_w) / 2.0
        _draw_media_slot(painter, cx, cy, center_w, center_w, center_media, 0, budgets.get("body"))

    return {"warnings": []}


@register_component("chronicle_columns")
def render_chronicle_columns(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render N vertical chronicle/phase columns with top header pill, card body, and bottom caption."""
    budgets = component.get("text_budget", {})
    columns = list(slot_data.get("columns", []))
    if not columns:
        return {"warnings": []}

    n = len(columns)
    gap = 0.18
    col_w = (box["w"] - gap * (n - 1)) / n
    hdr_h = 0.46
    ftr_h = 0.46 if any(c.get("footer") for c in columns) else 0.0
    body_h = box["h"] - hdr_h - (ftr_h + 0.14 if ftr_h else 0.0) - 0.12

    pts_items, pts_hs = [], []
    for col in columns:
        pts = col.get("points", [])
        if pts:
            pts_items.append(pts)
            pts_hs.append((body_h - body_h * 0.44 - 0.26) if col.get("media") else (body_h - 0.20))
    uniform_pts_pt = painter.uniform_font_size(
        pts_items, col_w - 0.20, pts_hs, size="body", budget=budgets.get("body"), bullet="arrow", line_spacing=1.18
    ) if pts_items else painter.size("body")
    uniform_ftr_pt = painter.uniform_font_size(
        [c["footer"] for c in columns if c.get("footer")], col_w - 0.16, ftr_h, size="caption", budget=budgets.get("footer")
    ) if ftr_h else painter.size("caption")

    for idx, col in enumerate(columns):
        cx = box["x"] + idx * (col_w + gap)
        painter.shape("round", cx, box["y"], col_w, hdr_h, fill="main", radius=0.14, name=f"cc_hdr_bg_{idx + 1}", background=True)
        painter.text(cx + 0.08, box["y"], col_w - 0.16, hdr_h, col.get("period", ""), size="pill", color="white", font="numeral", bold=True, align="center", budget=budgets.get("period"), slot=f"period_{idx + 1}", name=f"cc_hdr_txt_{idx + 1}", group="chronicle_headers")

        by = box["y"] + hdr_h + 0.12
        painter.shape("round", cx, by, col_w, body_h, fill="surface_light", line="border_muted", line_w=0.6, radius=0.04, name=f"cc_body_bg_{idx + 1}", background=True)
        media = col.get("media")
        points = col.get("points", [])
        if media:
            mh = body_h * 0.44
            _draw_media_slot(painter, cx + 0.10, by + 0.10, col_w - 0.20, mh, media, idx, budgets.get("body"))
            py, ph = by + mh + 0.18, body_h - mh - 0.26
        else:
            py, ph = by + 0.10, body_h - 0.20
        if points:
            painter.text(cx + 0.10, py, col_w - 0.20, ph, points, size=uniform_pts_pt, color="text_dark", font="body", bold=False, align="left", anchor="top", bullet="arrow", line_spacing=1.18, budget=budgets.get("body"), slot=f"points_{idx + 1}", name=f"cc_pts_txt_{idx + 1}", group="chronicle_bodies")

        if ftr_h and col.get("footer"):
            fy = box["y"] + box["h"] - ftr_h
            painter.shape("round", cx, fy, col_w, ftr_h, fill="deep", radius=0.08, name=f"cc_ftr_bg_{idx + 1}", background=True)
            painter.text(cx + 0.08, fy, col_w - 0.16, ftr_h, col["footer"], size=uniform_ftr_pt, color="white", font="body", bold=True, align="center", budget=budgets.get("footer"), slot=f"footer_{idx + 1}", name=f"cc_ftr_txt_{idx + 1}", group="chronicle_footers", role="micro")

    return {"warnings": []}


@register_component("io_architecture")
def render_io_architecture(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render Input -> Process/Model -> Output system architecture diagram (PPT4 Slide 9)."""
    budgets = component.get("text_budget", {})
    inputs_hdr = slot_data.get("inputs_header", "输入维度")
    process_hdr = slot_data.get("process_header", "核心处理模块")
    outputs_hdr = slot_data.get("outputs_header", "输出指标")
    inputs = list(slot_data.get("inputs", []))
    process_media = slot_data.get("process_media")
    process_note = slot_data.get("process_note", "")
    outputs = list(slot_data.get("outputs", []))

    in_w = box["w"] * 0.21
    out_w = box["w"] * 0.18
    arr_w = 0.38
    mid_w = box["w"] - in_w - out_w - 2 * arr_w
    hdr_h = 0.44
    body_y = box["y"] + hdr_h + 0.14
    body_h = box["h"] - hdr_h - 0.14

    # Column header pills
    for hx, hw, htxt, col in [
        (box["x"], in_w, inputs_hdr, "main"),
        (box["x"] + in_w + arr_w, mid_w, process_hdr, "main"),
        (box["x"] + box["w"] - out_w, out_w, outputs_hdr, "mid"),
    ]:
        painter.shape("round", hx, box["y"], hw, hdr_h, fill=col, radius=0.14, name=f"io_hdr_{htxt}", background=True)
        painter.text(hx + 0.06, box["y"], hw - 0.12, hdr_h, htxt, size="body", color="white", font="display", bold=True, align="center", budget=budgets.get("header"), slot="header", name=f"io_htxt_{htxt}")

    # Input chips stack
    if inputs:
        ni = len(inputs)
        igap = 0.10
        ih = (body_h - igap * (ni - 1)) / ni
        for idx, txt in enumerate(inputs):
            iy = body_y + idx * (ih + igap)
            painter.shape("round", box["x"], iy, in_w, ih, fill="bg_tint", line="light", line_w=0.6, radius=0.10, name=f"io_in_bg_{idx + 1}", background=True)
            painter.text(box["x"] + 0.06, iy, in_w - 0.12, ih, txt, size="body", color="text_dark", font="body", bold=True, align="center", budget=budgets.get("items"), slot=f"in_{idx + 1}", name=f"io_in_txt_{idx + 1}")

    # Center Process/Model card
    mx = box["x"] + in_w + arr_w
    painter.shape("round", mx, body_y, mid_w, body_h, fill="white", line="main", line_w=0.9, radius=0.04, shadow={"color": "main", "alpha": 0.06, "blur_pt": 14, "dist_pt": 2}, name="io_mid_bg", background=True)
    if process_note:
        painter.text(mx + 0.16, body_y + 0.10, mid_w - 0.32, 0.44, process_note, size="body", color="text_dark", font="body", bold=True, align="center", budget=budgets.get("process"), slot="process_note", name="io_mid_note")
    my_off = 0.62 if process_note else 0.16
    if process_media:
        _draw_media_slot(painter, mx + 0.16, body_y + my_off, mid_w - 0.32, body_h - my_off - 0.16, process_media, 0, budgets.get("process"))

    # Output blocks stack
    ox = box["x"] + box["w"] - out_w
    if outputs:
        no = len(outputs)
        ogap = 0.14
        oh = (body_h - ogap * (no - 1)) / no
        for idx, txt in enumerate(outputs):
            oy = body_y + idx * (oh + ogap)
            painter.shape("round", ox, oy, out_w, oh, fill="main", radius=0.08, name=f"io_out_bg_{idx + 1}", background=True)
            painter.text(ox + 0.06, oy + 0.04, out_w - 0.12, oh - 0.08, txt, size="pill", color="white", font="display", bold=True, align="center", budget=budgets.get("items"), slot=f"out_{idx + 1}", name=f"io_out_txt_{idx + 1}")

    # Connecting arrows
    ay = body_y + (body_h - 0.30) / 2.0
    painter.shape("down_arrow", box["x"] + in_w + 0.06, ay, arr_w - 0.12, 0.30, fill="main", rotation=-90, name="io_arr_l", background=True)
    painter.shape("down_arrow", mx + mid_w + 0.06, ay, arr_w - 0.12, 0.30, fill="main", rotation=-90, name="io_arr_r", background=True)

    return {"warnings": []}


@register_component("chevron_banner_steps")
def render_chevron_banner_steps(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render horizontal workflow step banner strip connected by arrows (PPT4 Slide 12 top)."""
    budgets = component.get("text_budget", {})
    steps = list(slot_data.get("steps", []))
    if not steps:
        return {"warnings": []}

    n = len(steps)
    arr_w = 0.28
    sw = (box["w"] - arr_w * (n - 1)) / n
    uniform_step_pt = painter.uniform_font_size(
        [str(st) for st in steps], sw - 0.16, box["h"] - 0.08, size="body", budget=budgets.get("steps")
    )
    for idx, st in enumerate(steps):
        sx = box["x"] + idx * (sw + arr_w)
        is_last = idx == n - 1
        painter.shape(
            "round",
            sx,
            box["y"],
            sw,
            box["h"],
            fill="main" if is_last else "bg_tint",
            line=None if is_last else "main",
            line_w=0.75,
            radius=0.10,
            name=f"cbs_bg_{idx + 1}",
            background=True,
        )
        painter.text(
            sx + 0.08,
            box["y"] + 0.04,
            sw - 0.16,
            box["h"] - 0.08,
            str(st),
            size=uniform_step_pt,
            color="white" if is_last else "main",
            font="display",
            bold=True,
            group="cbs_steps",
            align="center",
            budget=budgets.get("steps"),
            slot=f"step_{idx + 1}",
            name=f"cbs_txt_{idx + 1}",
        )
        if not is_last:
            painter.shape("triangle", sx + sw + 0.06, box["y"] + (box["h"] - 0.20) / 2.0, 0.16, 0.20, fill="main", rotation=90, name=f"cbs_arr_{idx + 1}", background=True)

    return {"warnings": []}
