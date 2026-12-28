"""Cover and Table-of-Contents component renderers."""

from __future__ import annotations

from typing import Any

from . import register_component
from ..pptx_helpers import Painter
from ..text_budget import _visual_units


@register_component("cover_hero")
def render_cover_hero(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render cover / closing hero zone (kicker pill, main title, subtitle, dual badge, authors)."""
    canvas = theme["canvas"]
    cw, ch = float(canvas["w_in"]), float(canvas["h_in"])
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    # Subtle bottom atmospheric fade above footer band
    footer_ratio = float(params.get("footer_height_ratio", 0.193))
    fade_h = ch * float(params.get("fade_height_ratio", 0.205))
    footer_y = ch * (1.0 - footer_ratio)
    painter.shape(
        "rect",
        0.0,
        max(0.0, footer_y - fade_h),
        cw,
        fade_h,
        gradient=[(0.0, "surface_light", 0.0), (1.0, "surface_light", 0.75)],
        angle=90,
        name="hero_bg_fade",
        background=True,
    )

    kicker = slot_data.get("kicker")
    if kicker:
        kw = cw * float(params.get("kicker_w_ratio", 0.50))
        kh = ch * float(params.get("kicker_h_ratio", 0.063))
        kx = (cw - kw) / 2.0
        ky = ch * float(params.get("kicker_y_ratio", 0.081))
        painter.shape(
            "round",
            kx,
            ky,
            kw,
            kh,
            gradient=[
                (0.0, "surface_light", 0.0),
                (0.35, "bg_tint", 0.85),
                (0.65, "bg_tint", 0.85),
                (1.0, "surface_light", 0.0),
            ],
            angle=0,
            radius=0.5,
            name="kicker_pill",
            background=True,
        )
        painter.text(
            kx + 0.2,
            ky,
            kw - 0.4,
            kh,
            kicker,
            size=params.get("kicker_size", "pill"),
            color=params.get("kicker_color", "text_dark"),
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("kicker"),
            slot="kicker",
            name="kicker_text",
        )

    title = slot_data.get("title", "")
    subtitle = slot_data.get("subtitle", "")
    title_w = cw * float(params.get("title_w_ratio", 0.88))
    title_x = (cw - title_w) / 2.0
    if subtitle:
        title_y = ch * float(params.get("title_y_ratio", 0.20))
        title_h = ch * float(params.get("title_h_ratio", 0.21))
    else:
        title_y = ch * float(params.get("title_only_y_ratio", 0.175))
        title_h = ch * float(params.get("title_only_h_ratio", 0.36))

    painter.text(
        title_x,
        title_y,
        title_w,
        title_h,
        title,
        size=params.get("title_size", "big_number"),
        color=params.get("title_color", "main"),
        font="display",
        bold=True,
        align="center",
        line_spacing=1.15,
        budget=budgets.get("title"),
        slot="title",
        name="hero_title",
    )

    if subtitle:
        sub_y = ch * float(params.get("subtitle_y_ratio", 0.422))
        sub_h = ch * float(params.get("subtitle_h_ratio", 0.112))
        painter.text(
            title_x,
            sub_y,
            title_w,
            sub_h,
            subtitle,
            size=params.get("subtitle_size", "title"),
            color=params.get("subtitle_color", "main"),
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("subtitle"),
            slot="subtitle",
            name="hero_subtitle",
        )

    role_badge = slot_data.get("role_badge", "")
    event_tag = slot_data.get("event_tag", "")
    if role_badge or event_tag:
        by = ch * float(params.get("badge_y_ratio", 0.575))
        bh = ch * float(params.get("badge_h_ratio", 0.068))
        badge_em = painter.size(params.get("badge_size", "lead")) / 72.0
        rw = (
            max(
                cw * float(params.get("role_w_ratio", 0.12)),
                min(cw * 0.28, _visual_units(str(role_badge)) * badge_em + 0.55),
            )
            if role_badge
            else 0.0
        )
        ew = (
            max(
                cw * float(params.get("tag_w_ratio", 0.14)),
                min(cw * 0.52, _visual_units(str(event_tag)) * badge_em + 0.55),
            )
            if event_tag
            else 0.0
        )
        gap = cw * 0.012 if (role_badge and event_tag) else 0.0
        total_bw = rw + ew + gap
        bx = (cw - total_bw) / 2.0

        if event_tag:
            painter.shape(
                "round",
                bx,
                by,
                total_bw,
                bh,
                gradient=[(0.0, "bg_tint", 0.9), (1.0, "bg_tint", 0.0)],
                angle=0,
                radius=0.5,
                name="badge_track",
                background=True,
            )
        if role_badge:
            painter.shape(
                "round",
                bx,
                by,
                rw,
                bh,
                fill=params.get("badge_fill", "mid"),
                radius=0.5,
                name="role_pill",
                background=True,
            )
            painter.text(
                bx,
                by,
                rw,
                bh,
                role_badge,
                size=params.get("badge_size", "lead"),
                color="white",
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("role_badge"),
                slot="role_badge",
                name="role_text",
            )
        if event_tag:
            painter.text(
                bx + rw + gap,
                by,
                ew,
                bh,
                event_tag,
                size=params.get("badge_size", "lead"),
                color=params.get("badge_fill", "mid"),
                font="body",
                bold=True,
                align="center",
                budget=budgets.get("event_tag"),
                slot="event_tag",
                name="tag_text",
            )

    authors = slot_data.get("authors")
    if authors:
        ay = ch * float(params.get("authors_y_ratio", 0.705))
        ah = ch * float(params.get("authors_h_ratio", 0.06))
        aw = cw * float(params.get("authors_w_ratio", 0.50))
        painter.text(
            (cw - aw) / 2.0,
            ay,
            aw,
            ah,
            authors,
            size=params.get("authors_size", "pill"),
            color="text_dark",
            font="body",
            bold=True,
            align="center",
            budget=budgets.get("authors"),
            slot="authors",
            name="authors_text",
        )

    return {"warnings": []}


@register_component("affiliation_footer")
def render_affiliation_footer(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render full-width deep-blue footer band with center white notch and affiliations."""
    canvas = theme["canvas"]
    cw, ch = float(canvas["w_in"]), float(canvas["h_in"])
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    bar_h = ch * float(params.get("bar_height_ratio", 0.193))
    bar_y = ch - bar_h

    painter.shape(
        "rect",
        0.0,
        bar_y,
        cw,
        bar_h,
        gradient=[(0.0, "main", 1.0), (1.0, "deep", 1.0)],
        angle=90,
        name="footer_band",
        background=True,
    )

    notch_w = cw * float(params.get("notch_w_ratio", 0.095))
    notch_h = ch * float(params.get("notch_h_ratio", 0.075))
    painter.shape(
        "triangle",
        (cw - notch_w) / 2.0,
        bar_y - 0.01,
        notch_w,
        notch_h,
        fill="white",
        flip_v=True,
        name="footer_notch",
        background=True,
    )

    items = list(slot_data.get("affiliations", []))
    if items:
        pad_x = cw * 0.03
        usable_w = cw - 2 * pad_x
        col_w = usable_w / len(items)
        row_y = bar_y + bar_h * 0.34
        row_h = bar_h * 0.34
        for idx, text in enumerate(items):
            cx = pad_x + idx * col_w
            painter.text(
                cx + 0.08,
                row_y,
                col_w - 0.16,
                row_h,
                text,
                size=params.get("item_size", "body"),
                color="white",
                font="body",
                bold=False,
                align="center",
                budget=budgets.get("affiliations"),
                slot=f"affiliation_{idx + 1}",
                name=f"affiliation_{idx + 1}",
            )
            if idx < len(items) - 1:
                div_x = cx + col_w
                painter.line(
                    div_x,
                    row_y + row_h * 0.2,
                    div_x,
                    row_y + row_h * 0.8,
                    color="white",
                    width_pt=1.0,
                    alpha=0.55,
                    name=f"aff_div_{idx + 1}",
                )

    return {"warnings": []}


@register_component("toc_sidebar")
def render_toc_sidebar(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render outer frame card and left deep-blue notched TOC sidebar."""
    canvas = theme["canvas"]
    cw, ch = float(canvas["w_in"]), float(canvas["h_in"])
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    # Outer white bordered card on right
    card_x = cw * 0.04
    card_y = ch * 0.117
    card_w = cw * 0.92
    card_h = ch * 0.765
    painter.shape(
        "round",
        card_x,
        card_y,
        card_w,
        card_h,
        fill="white",
        line="main",
        line_w=0.75,
        radius=0.02,
        shadow={"color": "main", "alpha": 0.10, "blur_pt": 18, "dist_pt": 2},
        name="toc_outer_card",
        background=True,
    )

    # Angled notched or clean rectangular left sidebar
    sb_w = cw * float(params.get("sidebar_width_ratio", 0.303))
    variant = params.get("variant", "notched")
    if variant == "clean":
        painter.shape(
            "rect",
            0.0,
            0.0,
            sb_w,
            ch,
            gradient=[(0.0, "main", 1.0), (1.0, "deep", 1.0)],
            angle=135,
            name="toc_sidebar_bg",
            background=True,
        )
        # Right chevron tab pointing into TOC card
        tab_w = cw * 0.015
        tab_h = ch * 0.60
        painter.polygon(
            [(sb_w, ch * 0.20), (sb_w + tab_w, ch * 0.26), (sb_w + tab_w, ch * 0.74), (sb_w, ch * 0.80)],
            fill="main",
            alpha=0.12,
            name="toc_sidebar_tab",
            background=True,
        )
    else:
        tip_w = cw * 0.020
        mid_y = ch * 0.50
        notch_dy = ch * 0.033
        pts = [
            (0.0, 0.0),
            (sb_w, 0.0),
            (sb_w, mid_y - notch_dy),
            (sb_w + tip_w, mid_y),
            (sb_w, mid_y + notch_dy),
            (sb_w, ch),
            (0.0, ch),
        ]
        painter.polygon(pts, fill="main", name="toc_sidebar_bg", background=True)

    # Subtle translucent geometric parallelograms inside sidebar
    painter.shape(
        "parallelogram",
        sb_w * 0.26,
        ch * 0.165,
        sb_w * 0.31,
        ch * 0.32,
        gradient=[(0.0, "white", 0.22), (0.8, "white", 0.0)],
        angle=90,
        adjust={0: 0.44},
        name="toc_deco_1",
        background=True,
    )
    painter.shape(
        "parallelogram",
        sb_w * 0.20,
        ch * 0.245,
        sb_w * 0.20,
        ch * 0.20,
        gradient=[(0.0, "white", 0.18), (0.8, "white", 0.0)],
        angle=90,
        adjust={0: 0.44},
        name="toc_deco_2",
        background=True,
    )

    title = slot_data.get("title", "汇报提纲")
    subtitle_en = slot_data.get("subtitle_en", "CONTENTS")

    painter.text(
        sb_w * 0.43,
        ch * 0.17,
        sb_w * 0.39,
        ch * 0.62,
        title,
        size=params.get("title_size", 56),
        color="white",
        font="display",
        bold=True,
        align="center",
        anchor="middle",
        line_spacing=1.08,
        vertical_stack=True,
        budget=budgets.get("title"),
        slot="title",
        name="toc_sidebar_title",
        role="display",
    )

    line_x = sb_w * 0.45
    painter.line(
        line_x,
        ch * 0.43,
        line_x,
        ch * 0.80,
        color="white",
        width_pt=0.75,
        alpha=0.25,
        name="toc_sidebar_rule",
    )

    painter.text(
        sb_w * 0.14,
        ch * 0.48,
        sb_w * 0.28,
        ch * 0.38,
        subtitle_en,
        size=params.get("subtitle_size", 24),
        color="white",
        font="numeral",
        bold=True,
        align="center",
        anchor="middle",
        alpha=0.30,
        rotation=90,
        budget=budgets.get("subtitle_en"),
        slot="subtitle_en",
        name="toc_sidebar_en",
        role="display",
    )

    return {"warnings": []}


@register_component("toc_list")
def render_toc_list(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render numbered TOC pill rows with active item highlight."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    items = list(slot_data.get("items", []))
    if not items:
        return {"warnings": []}

    active_idx = int(slot_data.get("active_index", 0))
    painter.toc_active_index = active_idx
    overview_mode = active_idx < 0
    cn_nums = ["一", "二", "三", "四", "五", "六", "七", "八"]
    use_cn = bool(params.get("use_chinese_numerals", True))
    zero_pad = bool(params.get("zero_pad", False))

    n = len(items)
    row_h = min(0.98, box["h"] / max(n, 1) * 0.68)
    gap = (box["h"] - n * row_h) / max(n - 1, 1) if n > 1 else 0.0
    circle_d = row_h * 0.90
    pill_h = circle_d * 0.88
    label_w = max(0.8, box["w"] - circle_d - 0.30)
    uniform_item_pt = painter.uniform_font_size(
        items,
        label_w,
        row_h,
        size=params.get("item_size", "lead"),
        budget=budgets.get("items"),
    )

    for idx, label in enumerate(items):
        is_active = overview_mode or (idx == active_idx)
        ry = box["y"] + idx * (row_h + gap)
        cy = ry + (row_h - circle_d) / 2.0
        pill_y = ry + (row_h - pill_h) / 2.0
        pill_x = box["x"] + circle_d * 0.50
        pill_w = max(1.0, box["w"] - circle_d * 0.50)

        border_color = "main" if is_active else "border_muted"
        badge_fill = "main" if is_active else "border_muted"
        text_color = ("text_dark" if overview_mode else "main") if is_active else "text_mid"

        painter.shape(
            "round",
            pill_x,
            pill_y,
            pill_w,
            pill_h,
            gradient=[(0.0, "white", 1.0), (0.65, "white", 0.95), (1.0, "white", 0.0)],
            angle=0,
            line_gradient=[(0.0, border_color, 1.0), (0.92, border_color, 0.0)],
            line_w=(0.75 if overview_mode else 0.9) if is_active else 0.6,
            radius=0.5,
            shadow={"color": "main", "alpha": (0.07 if overview_mode else 0.10) if is_active else 0.04, "blur_pt": 20, "dist_pt": 3},
            name=f"toc_pill_{idx + 1}",
            background=True,
        )

        painter.shape(
            "oval",
            box["x"],
            cy,
            circle_d,
            circle_d,
            fill=badge_fill,
            line="white",
            line_w=1.0,
            name=f"toc_badge_{idx + 1}",
            background=True,
        )

        if use_cn and idx < len(cn_nums):
            num_str = cn_nums[idx]
        elif zero_pad:
            num_str = f"{idx + 1:02d}"
        else:
            num_str = str(idx + 1)
        painter.text(
            box["x"],
            cy,
            circle_d,
            circle_d,
            num_str,
            size=params.get("badge_size", "lead"),
            color="white",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("badge"),
            slot=f"badge_{idx + 1}",
            name=f"toc_num_{idx + 1}",
        )

        painter.text(
            box["x"] + circle_d + 0.20,
            ry,
            label_w,
            row_h,
            label,
            size=uniform_item_pt,
            color=text_color,
            font="body",
            bold=is_active,
            align="left",
            budget=budgets.get("items"),
            slot=f"item_{idx + 1}",
            name=f"toc_label_{idx + 1}",
            group="toc_items",
        )

    return {"warnings": []}
