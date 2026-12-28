"""Logic & consulting diagram components extracted from PPT B:
pyramid_layers, concentric_rings, venn_intersection, lifecycle_stages,
funnel_conversion, and hub_mindmap.
"""

from __future__ import annotations

import math
from typing import Any

from . import register_component
from ..pptx_helpers import Painter


@register_component("pyramid_layers")
def render_pyramid_layers(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render stacked stepped pyramid layers on left + aligned side callout cards on right."""
    budgets = component.get("text_budget", {})
    layers = list(slot_data.get("layers", []))
    if not layers:
        return {"warnings": []}

    n = len(layers)
    has_notes = any(isinstance(l, dict) and l.get("note") for l in layers)
    pyr_w = box["w"] * (0.48 if has_notes else 0.85)
    pyr_cx = box["x"] + (pyr_w / 2.0 if has_notes else box["w"] / 2.0)

    gap_y = 0.12
    layer_h = (box["h"] - gap_y * (n - 1)) / n
    min_w = pyr_w * 0.34
    fills = ["deep", "main", "mid", "light", "bg_tint"]
    layer_titles = [l.get("title", "") if isinstance(l, dict) else str(l) for l in layers]
    layer_widths = [min_w + (pyr_w - min_w) * ((i + 1) / n) - 0.16 for i in range(n)]
    uniform_title_pt = painter.uniform_font_size(layer_titles, layer_widths, layer_h - 0.06, size="body", budget=budgets.get("title"))
    nx_all = box["x"] + pyr_w + 0.38
    nw_all = box["x"] + box["w"] - nx_all
    layer_notes = [l.get("note", "") for l in layers if isinstance(l, dict) and l.get("note")]
    uniform_note_pt = painter.uniform_font_size(layer_notes, nw_all - 0.24, layer_h - 0.08, size="body", budget=budgets.get("note")) if layer_notes else painter.size("body")

    for idx, layer in enumerate(layers):
        ly = box["y"] + idx * (layer_h + gap_y)
        frac = (idx + 1) / n
        lw = min_w + (pyr_w - min_w) * frac
        lx = pyr_cx - lw / 2.0
        fill_c = fills[min(idx, len(fills) - 1)]
        txt_c = "white" if fill_c in ("deep", "main", "mid") else "text_dark"

        title = layer_titles[idx]
        painter.shape(
            "round",
            lx,
            ly,
            lw,
            layer_h,
            fill=fill_c,
            line="white",
            line_w=0.8,
            radius=0.06,
            name=f"pyr_layer_bg_{idx + 1}",
            background=True,
        )
        painter.text(
            lx + 0.08,
            ly + 0.03,
            lw - 0.16,
            layer_h - 0.06,
            title,
            size=uniform_title_pt,
            color=txt_c,
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("title"),
            slot=f"layer_{idx + 1}",
            name=f"pyr_layer_txt_{idx + 1}",
            group="pyr_titles",
        )

        if has_notes and isinstance(layer, dict) and layer.get("note"):
            nx = nx_all
            nw = nw_all
            painter.line(
                lx + lw,
                ly + layer_h / 2.0,
                nx - 0.04,
                ly + layer_h / 2.0,
                color="light",
                width_pt=1.0,
                dash="dash",
                name=f"pyr_conn_{idx + 1}",
            )
            painter.shape(
                "round",
                nx,
                ly,
                nw,
                layer_h,
                fill="surface_light",
                line="border_muted",
                line_w=0.6,
                radius=0.06,
                name=f"pyr_note_bg_{idx + 1}",
                background=True,
            )
            painter.text(
                nx + 0.12,
                ly + 0.04,
                nw - 0.24,
                layer_h - 0.08,
                layer["note"],
                size=uniform_note_pt,
                color="text_dark",
                font="body",
                bold=False,
                align="left",
                budget=budgets.get("note"),
                slot=f"note_{idx + 1}",
                name=f"pyr_note_txt_{idx + 1}",
                group="pyr_notes",
            )

    return {"warnings": []}


@register_component("concentric_rings")
def render_concentric_rings(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render concentric target rings with center core and radial satellite nodes."""
    budgets = component.get("text_budget", {})
    core = slot_data.get("core", "核心定位")
    mid_ring = slot_data.get("mid_ring", "")
    nodes = list(slot_data.get("nodes", []))

    cx = box["x"] + box["w"] / 2.0
    cy = box["y"] + box["h"] / 2.0
    outer_d = min(box["h"] * 0.86, box["w"] * 0.56)
    mid_d = outer_d * 0.68
    core_d = outer_d * 0.38

    painter.shape("oval", cx - outer_d / 2.0, cy - outer_d / 2.0, outer_d, outer_d, fill="surface_light", line="light", line_w=1.2, dash="dash", name="ring_outer", background=True)
    painter.shape("oval", cx - mid_d / 2.0, cy - mid_d / 2.0, mid_d, mid_d, fill="bg_tint", line="mid", line_w=1.0, name="ring_mid", background=True)
    if mid_ring:
        painter.text(cx - mid_d * 0.35, cy - mid_d * 0.45, mid_d * 0.70, 0.34, mid_ring, size="body", color="main", font="display", bold=True, align="center", budget=budgets.get("core"), slot="mid_ring", name="ring_mid_txt")

    painter.shape("oval", cx - core_d / 2.0, cy - core_d / 2.0, core_d, core_d, fill="main", line="white", line_w=2.5, shadow={"color": "main", "alpha": 0.16, "blur_pt": 14, "dist_pt": 2}, name="ring_core", background=True)
    painter.text(cx - core_d * 0.42, cy - core_d * 0.32, core_d * 0.84, core_d * 0.64, core, size="pill", color="white", font="display", bold=True, align="center", budget=budgets.get("core"), slot="core", name="ring_core_txt")

    if nodes:
        n = len(nodes)
        nw = min(2.45, box["w"] * 0.22)
        nh = 0.72
        rad_x = max(outer_d / 2.0 + nw * 0.35, box["w"] * 0.37)
        rad_y = max(outer_d / 2.0 - 0.15, box["h"] * 0.39)
        node_txts = [
            f"{(nd.get('title', '') if isinstance(nd, dict) else str(nd))}\n{nd.get('desc', '')}"
            if (isinstance(nd, dict) and nd.get("desc"))
            else (nd.get("title", "") if isinstance(nd, dict) else str(nd))
            for nd in nodes
        ]
        uniform_node_pt = painter.uniform_font_size(
            node_txts, nw - 0.16, nh - 0.06, size="body", budget=budgets.get("nodes")
        )
        for idx, node in enumerate(nodes):
            ang = -math.pi / 2.0 + (2.0 * math.pi * idx) / n
            nx = max(box["x"], min(box["x"] + box["w"] - nw, cx + math.cos(ang) * rad_x - nw / 2.0))
            ny = max(box["y"], min(box["y"] + box["h"] - nh, cy + math.sin(ang) * rad_y - nh / 2.0))
            ncx, ncy = nx + nw / 2.0, ny + nh / 2.0
            sx1 = cx + math.cos(ang) * (outer_d / 2.0)
            sy1 = cy + math.sin(ang) * (outer_d / 2.0)
            dx, dy = ncx - cx, ncy - cy
            tx = ((nw / 2.0 + 0.03) / abs(dx)) if abs(dx) > 1e-6 else 1e9
            ty = ((nh / 2.0 + 0.03) / abs(dy)) if abs(dy) > 1e-6 else 1e9
            t_edge = min(tx, ty)
            sx2 = ncx - dx * t_edge
            sy2 = ncy - dy * t_edge
            if (sx2 - cx) * dx + (sy2 - cy) * dy > (sx1 - cx) * dx + (sy1 - cy) * dy:
                painter.line(sx1, sy1, sx2, sy2, color="light", width_pt=0.9, dash="dash", name=f"ring_spoke_{idx + 1}", background=True)
            painter.shape("round", nx, ny, nw, nh, fill="white", line="main", line_w=0.8, radius=0.08, shadow={"color": "main", "alpha": 0.08, "blur_pt": 12, "dist_pt": 2}, name=f"ring_node_bg_{idx + 1}", background=True)
            painter.text(nx + 0.08, ny + 0.03, nw - 0.16, nh - 0.06, node_txts[idx], size=uniform_node_pt, color="main", font="body", bold=True, align="center", budget=budgets.get("nodes"), slot=f"node_{idx + 1}", name=f"ring_node_txt_{idx + 1}", group="ring_nodes")

    return {"warnings": []}


@register_component("venn_intersection")
def render_venn_intersection(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render overlapping two-circle Venn diagram with side callout cards and center intersection."""
    budgets = component.get("text_budget", {})
    left = slot_data.get("left", {})
    right = slot_data.get("right", {})
    center = slot_data.get("center", "融合协同")

    side_w = box["w"] * 0.25
    venn_w = box["w"] - 2 * side_w - 0.40
    circle_d = min(box["h"] * 0.78, venn_w * 0.62)
    cy = box["y"] + box["h"] / 2.0
    cx = box["x"] + box["w"] / 2.0
    offset = circle_d * 0.34

    # Left & Right large Venn circles
    painter.shape("oval", cx - offset - circle_d / 2.0, cy - circle_d / 2.0, circle_d, circle_d, fill="main", alpha=0.88, line="white", line_w=1.5, name="venn_c_left", background=True)
    painter.shape("oval", cx + offset - circle_d / 2.0, cy - circle_d / 2.0, circle_d, circle_d, fill="deep", alpha=0.88, line="white", line_w=1.5, name="venn_c_right", background=True)

    # Circle labels & center intersection pill
    painter.text(cx - offset - circle_d * 0.34, cy - 0.38, circle_d * 0.46, 0.76, left.get("title", "维度 A"), size="lead", color="white", font="display", bold=True, align="center", budget=budgets.get("title"), slot="left_title", name="venn_l_txt")
    painter.text(cx + offset - circle_d * 0.12, cy - 0.38, circle_d * 0.46, 0.76, right.get("title", "维度 B"), size="lead", color="white", font="display", bold=True, align="center", budget=budgets.get("title"), slot="right_title", name="venn_r_txt")

    iw, ih = min(1.50, circle_d * 0.44), 0.56
    painter.shape("round", cx - iw / 2.0, cy - ih / 2.0, iw, ih, fill="white", line="main", line_w=1.0, radius=0.14, name="venn_inter_bg", background=True)
    painter.text(cx - iw / 2.0 + 0.04, cy - ih / 2.0, iw - 0.08, ih, center, size="body", color="main", font="display", bold=True, align="center", budget=budgets.get("center"), slot="center", name="venn_inter_txt")

    # Outer side callout cards
    for sx, side_data, key in [(box["x"], left, "left"), (box["x"] + box["w"] - side_w, right, "right")]:
        pts = list(side_data.get("points", []))
        if pts:
            painter.shape("round", sx, box["y"] + 0.25, side_w, box["h"] - 0.50, fill="surface_light", line="border_muted", line_w=0.6, radius=0.05, name=f"venn_side_{key}", background=True)
            painter.text(sx + 0.12, box["y"] + 0.35, side_w - 0.24, box["h"] - 0.70, pts, size="body", color="text_dark", font="body", bold=False, align="left", anchor="middle", bullet="arrow", line_spacing=1.22, budget=budgets.get("points"), slot=f"{key}_points", name=f"venn_side_txt_{key}")

    return {"warnings": []}


@register_component("lifecycle_stages")
def render_lifecycle_stages(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render N sequential stage cards with top circular badges, body metrics, and phase bar."""
    budgets = component.get("text_budget", {})
    stages = list(slot_data.get("stages", []))
    if not stages:
        return {"warnings": []}

    n = len(stages)
    gap = 0.18
    cw = (box["w"] - gap * (n - 1)) / n
    badge_d = 0.58
    footer_h = 0.44 if any(s.get("phase") for s in stages) else 0.0
    card_top = box["y"] + badge_d * 0.48
    card_h = box["h"] - badge_d * 0.48 - (footer_h + 0.14 if footer_h else 0.0)
    ty_all = box["y"] + badge_d + 0.08
    body_h_each = max(0.4, card_top + card_h - ty_all - 0.56)
    uniform_lc_ttl = painter.uniform_font_size([s.get("title", "") for s in stages], cw - 0.16, 0.38, size="pill", budget=budgets.get("title"))
    uniform_lc_body = painter.uniform_font_size([s.get("body", "") for s in stages], cw - 0.20, body_h_each, size="body", budget=budgets.get("body"), line_spacing=1.18)
    uniform_lc_ph = painter.uniform_font_size([s["phase"] for s in stages if s.get("phase")], cw - 0.12, footer_h, size="caption", budget=budgets.get("phase")) if footer_h else painter.size("caption")

    for idx, st in enumerate(stages):
        cx = box["x"] + idx * (cw + gap)
        painter.shape("round", cx, card_top, cw, card_h, fill="surface_light", line="light", line_w=0.7, radius=0.05, shadow={"color": "main", "alpha": 0.06, "blur_pt": 12, "dist_pt": 2}, name=f"lc_card_{idx + 1}", background=True)

        bx = cx + (cw - badge_d) / 2.0
        painter.shape("oval", bx, box["y"], badge_d, badge_d, fill="main" if idx == n // 2 else "mid", line="white", line_w=2.0, name=f"lc_badge_bg_{idx + 1}", background=True)
        painter.text(bx, box["y"], badge_d, badge_d, st.get("code", str(idx + 1)), size="pill", color="white", font="numeral", bold=True, align="center", budget=budgets.get("code"), slot=f"code_{idx + 1}", name=f"lc_badge_txt_{idx + 1}", group="lc_codes")

        ty = ty_all
        painter.text(cx + 0.08, ty, cw - 0.16, 0.38, st.get("title", ""), size=uniform_lc_ttl, color="main", font="display", bold=True, align="center", budget=budgets.get("title"), slot=f"title_{idx + 1}", name=f"lc_ttl_{idx + 1}", group="lc_titles")
        painter.line(cx + 0.22, ty + 0.42, cx + cw - 0.22, ty + 0.42, color="light", width_pt=0.8, name=f"lc_div_{idx + 1}")
        painter.text(cx + 0.10, ty + 0.48, cw - 0.20, body_h_each, st.get("body", ""), size=uniform_lc_body, color="text_dark", font="body", bold=False, align="left", anchor="top", line_spacing=1.18, budget=budgets.get("body"), slot=f"body_{idx + 1}", name=f"lc_body_{idx + 1}", group="lc_bodies")

        if footer_h and st.get("phase"):
            fy = box["y"] + box["h"] - footer_h
            painter.shape("round", cx, fy, cw, footer_h, fill="bg_tint", line="main", line_w=0.6, radius=0.08, name=f"lc_ph_bg_{idx + 1}", background=True)
            painter.text(cx + 0.06, fy, cw - 0.12, footer_h, st["phase"], size=uniform_lc_ph, color="main", font="display", bold=True, align="center", budget=budgets.get("phase"), slot=f"phase_{idx + 1}", name=f"lc_ph_txt_{idx + 1}", group="lc_phases", role="micro")

    return {"warnings": []}


@register_component("funnel_conversion")
def render_funnel_conversion(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render Source Pills -> Hub -> Core Action Stack -> Target Outcomes (PPT B Slide 3)."""
    budgets = component.get("text_budget", {})
    sources = list(slot_data.get("sources", []))
    hub = slot_data.get("hub", "核心聚合")
    actions = list(slot_data.get("actions", []))
    targets = list(slot_data.get("targets", []))

    src_w = box["w"] * 0.18
    hub_d = min(box["h"] * 0.30, box["w"] * 0.12)
    act_w = box["w"] * 0.38
    tgt_w = box["w"] * 0.20
    gap = (box["w"] - src_w - hub_d - act_w - tgt_w) / 3.0

    # 1. Sources column
    if sources:
        ns = len(sources)
        sgap = 0.12
        sh = (box["h"] - sgap * (ns - 1)) / ns
        uniform_src_pt = painter.uniform_font_size(sources, src_w - 0.16, sh, size="body", budget=budgets.get("items"))
        for idx, stxt in enumerate(sources):
            sy = box["y"] + idx * (sh + sgap)
            painter.shape("round", box["x"], sy, src_w, sh, fill="surface_light", line="light", line_w=0.6, radius=0.06, name=f"fc_src_bg_{idx + 1}", background=True)
            painter.text(box["x"] + 0.08, sy, src_w - 0.16, sh, stxt, size=uniform_src_pt, color="main", font="body", bold=True, align="center", budget=budgets.get("items"), slot=f"src_{idx + 1}", name=f"fc_src_txt_{idx + 1}", group="fc_sources")

    # 2. Funnel hub circle
    hx = box["x"] + src_w + gap
    hy = box["y"] + (box["h"] - hub_d) / 2.0
    painter.shape("oval", hx, hy, hub_d, hub_d, fill="main", line="white", line_w=2.0, name="fc_hub_bg", background=True)
    painter.text(hx + 0.08, hy + 0.08, hub_d - 0.16, hub_d - 0.16, hub, size="body", color="white", font="display", bold=True, align="center", budget=budgets.get("hub"), slot="hub", name="fc_hub_txt")

    # 3. Core Actions stack
    ax = hx + hub_d + gap
    if actions:
        na = len(actions)
        agap = 0.16
        ah = (box["h"] - agap * (na - 1)) / na
        act_txts = [
            f"{a.get('title', '')}\n{a.get('body', '')}" if (isinstance(a, dict) and a.get("title")) else (a.get("body", str(a)) if isinstance(a, dict) else str(a))
            for a in actions
        ]
        uniform_act_pt = painter.uniform_font_size(act_txts, act_w - 0.28, ah - 0.12, size="body", budget=budgets.get("actions"))
        for idx, act in enumerate(actions):
            ay = box["y"] + idx * (ah + agap)
            title = act.get("title", "") if isinstance(act, dict) else ""
            painter.shape("round", ax, ay, act_w, ah, fill="main" if idx == 0 else "mid", radius=0.06, name=f"fc_act_bg_{idx + 1}", background=True)
            painter.text(ax + 0.14, ay + 0.06, act_w - 0.28, ah - 0.12, act_txts[idx], size=uniform_act_pt, color="white", font="body", bold=bool(title), align="left", budget=budgets.get("actions"), slot=f"act_{idx + 1}", name=f"fc_act_txt_{idx + 1}", group="fc_actions")

    # 4. Target outcomes column
    tx = ax + act_w + gap
    if targets:
        nt = len(targets)
        tgap = 0.14
        th = (box["h"] - tgap * (nt - 1)) / nt
        uniform_tgt_pt = painter.uniform_font_size(targets, tgt_w - 0.20, th - 0.08, size="body", budget=budgets.get("items"))
        for idx, ttxt in enumerate(targets):
            ty = box["y"] + idx * (th + tgap)
            painter.shape("round", tx, ty, tgt_w, th, fill="bg_tint", line="main", line_w=0.8, radius=0.08, name=f"fc_tgt_bg_{idx + 1}", background=True)
            painter.text(tx + 0.10, ty + 0.04, tgt_w - 0.20, th - 0.08, ttxt, size=uniform_tgt_pt, color="main", font="display", bold=True, align="center", budget=budgets.get("items"), slot=f"tgt_{idx + 1}", name=f"fc_tgt_txt_{idx + 1}", group="fc_targets")

    # Arrows connecting columns
    cy = box["y"] + box["h"] / 2.0
    painter.shape("triangle", box["x"] + src_w + gap * 0.35, cy - 0.12, 0.16, 0.24, fill="main", rotation=90, name="fc_a1", background=True)
    painter.shape("triangle", hx + hub_d + gap * 0.35, cy - 0.12, 0.16, 0.24, fill="main", rotation=90, name="fc_a2", background=True)
    painter.shape("triangle", ax + act_w + gap * 0.35, cy - 0.12, 0.16, 0.24, fill="main", rotation=90, name="fc_a3", background=True)

    return {"warnings": []}


@register_component("hub_mindmap")
def render_hub_mindmap(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render Root -> Mid-Branch Nodes -> Leaf Nodes horizontal logic tree (PPT B Slides 4, 66, 68)."""
    budgets = component.get("text_budget", {})
    root = slot_data.get("root", "核心主题")
    branches = list(slot_data.get("branches", []))
    if not branches:
        return {"warnings": []}

    root_w = box["w"] * 0.20
    branch_w = box["w"] * 0.28
    leaf_w = box["w"] * 0.34
    gap = (box["w"] - root_w - branch_w - leaf_w) / 2.0

    # Root circle/card on left
    root_d = min(root_w, box["h"] * 0.40)
    rx = box["x"] + (root_w - root_d) / 2.0
    ry = box["y"] + (box["h"] - root_d) / 2.0
    painter.shape("oval", rx, ry, root_d, root_d, fill="main", line="white", line_w=2.0, shadow={"color": "main", "alpha": 0.14, "blur_pt": 14, "dist_pt": 2}, name="hm_root_bg", background=True)
    painter.text(rx + 0.10, ry + 0.10, root_d - 0.20, root_d - 0.20, root, size="pill", color="white", font="display", bold=True, align="center", budget=budgets.get("root"), slot="root", name="hm_root_txt")

    nb = len(branches)
    bgap = 0.20
    bh = (box["h"] - bgap * (nb - 1)) / nb
    bx = box["x"] + root_w + gap
    lx = bx + branch_w + gap

    root_cy = ry + root_d / 2.0
    uniform_br_pt = painter.uniform_font_size(
        [b.get("title", "") for b in branches], branch_w - 0.20, bh * 0.72, size="body", budget=budgets.get("branch")
    )
    all_leaves = [lf for b in branches for lf in b.get("leaves", [])]
    max_leaves = max((len(b.get("leaves", [])) for b in branches), default=1)
    min_lh = (bh - 0.08 * max(max_leaves - 1, 0)) / max(max_leaves, 1)
    uniform_lf_pt = painter.uniform_font_size(
        all_leaves, leaf_w - 0.20, max(0.24, min_lh - 0.04), size="body", budget=budgets.get("leaf")
    ) if all_leaves else painter.size("body")

    for bi, br in enumerate(branches):
        by = box["y"] + bi * (bh + bgap)
        b_cy = by + bh / 2.0
        painter.line(rx + root_d, root_cy, bx, b_cy, color="light", width_pt=1.2, name=f"hm_rb_line_{bi + 1}", background=True)

        painter.shape("round", bx, by + bh * 0.12, branch_w, bh * 0.76, fill="mid" if bi % 2 == 0 else "main", radius=0.08, name=f"hm_br_bg_{bi + 1}", background=True)
        painter.text(bx + 0.10, by + bh * 0.14, branch_w - 0.20, bh * 0.72, br.get("title", ""), size=uniform_br_pt, color="white", font="display", bold=True, align="center", budget=budgets.get("branch"), slot=f"br_{bi + 1}", name=f"hm_br_txt_{bi + 1}", group="hm_branches")

        leaves = list(br.get("leaves", []))
        if leaves:
            nl = len(leaves)
            lgap = 0.08
            lh = (bh - lgap * (nl - 1)) / nl
            for li, ltxt in enumerate(leaves):
                ly = by + li * (lh + lgap)
                painter.line(bx + branch_w, b_cy, lx, ly + lh / 2.0, color="light", width_pt=0.9, dash="dash", name=f"hm_bl_line_{bi + 1}_{li + 1}", background=True)
                painter.shape("round", lx, ly, leaf_w, lh, fill="surface_light", line="border_muted", line_w=0.6, radius=0.06, name=f"hm_lf_bg_{bi + 1}_{li + 1}", background=True)
                painter.text(lx + 0.10, ly + 0.02, leaf_w - 0.20, lh - 0.04, ltxt, size=uniform_lf_pt, color="text_dark", font="body", bold=False, align="left", budget=budgets.get("leaf"), slot=f"lf_{bi + 1}_{li + 1}", name=f"hm_lf_txt_{bi + 1}_{li + 1}", group="hm_leaves")

    return {"warnings": []}
