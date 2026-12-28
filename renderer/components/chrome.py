"""Slide chrome components: section header, lead summary banner, and bottom tag conclusion bar."""

from __future__ import annotations

from typing import Any

from . import register_component
from ..pptx_helpers import Painter


@register_component("section_header")
def render_section_header(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render top section badge + title + segmented divider line + bottom slide accent bar."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    badge = slot_data.get("badge", "1.1")
    title = slot_data.get("title", "")
    variant = params.get("variant", "pill")
    painter.header_variant_used = variant
    if badge and len(str(badge).strip()) <= 6:
        painter.section_badge = str(badge).strip()

    pill_w = min(1.10, box["w"] * float(params.get("badge_w_ratio", 0.072)))
    pill_h = min(0.46, box["h"] * 0.68)
    pill_y = box["y"] + 0.02

    if variant == "left_bar":
        bar_w = 0.09
        subtitle = slot_data.get("subtitle") or badge
        has_sub = bool(subtitle)
        bar_h = min(0.58 if has_sub else 0.46, max(0.36, box["h"] - 0.04))
        painter.shape(
            "rect",
            box["x"],
            box["y"] + 0.02,
            bar_w,
            bar_h,
            fill=params.get("badge_fill", "main"),
            name="header_left_bar",
            background=True,
        )
        title_h = min(0.38, box["h"] * 0.58) if has_sub else min(0.52, box["h"])
        painter.text(
            box["x"] + bar_w + 0.14,
            box["y"] - 0.02,
            box["w"] - bar_w - 0.14,
            title_h,
            title,
            size=params.get("title_size", "title"),
            color=params.get("title_color", "text_dark"),
            font="display",
            bold=True,
            align="left",
            anchor="middle" if not has_sub else "top",
            budget=budgets.get("title"),
            slot="title",
            name="header_title_text",
        )
        if has_sub:
            sub_y = box["y"] + title_h
            sub_h = max(0.22, box["h"] - title_h + 0.02)
            sub_budget = budgets.get("subtitle") or {
                "max_chars": 48,
                "chars_per_line": 48,
                "overflow_strategy": "shrink_font",
                "min_font_size_pt": 9,
            }
            painter.text(
                box["x"] + bar_w + 0.14,
                sub_y,
                box["w"] - bar_w - 0.14,
                sub_h,
                subtitle,
                size="caption",
                color="text_mid",
                font="body",
                bold=False,
                align="left",
                anchor="top",
                budget=sub_budget,
                slot="subtitle",
                name="header_subtitle_text",
                role="micro",
            )
    elif variant == "full_bar":
        canvas = theme["canvas"]
        cw = float(canvas["w_in"])
        bar_h = box["y"] + pill_h + 0.14
        short_badge = badge.strip() if (badge and len(badge.strip()) <= 6) else ""
        painter.shape(
            "rect",
            0.0,
            0.0,
            cw,
            bar_h,
            fill=params.get("badge_fill", "main"),
            name="header_full_bar_bg",
            background=True,
        )
        painter.text(
            box["x"],
            box["y"] - 0.02,
            box["w"],
            pill_h + 0.10,
            f"{short_badge}  {title}".strip() if short_badge else title,
            size=params.get("title_size", "title"),
            color="white",
            font="display",
            bold=True,
            align="left",
            anchor="middle",
            budget=budgets.get("title"),
            slot="title",
            name="header_title_text",
        )
    else:
        short_badge = badge.strip() if (badge and len(badge.strip()) <= 6) else ""
        if short_badge:
            if variant == "open_numeral":
                painter.text(
                    box["x"],
                    box["y"] - 0.04,
                    pill_w,
                    pill_h + 0.14,
                    short_badge,
                    size=params.get("badge_size", "title"),
                    color=params.get("badge_fill", "main"),
                    font="numeral",
                    bold=True,
                    align="left",
                    budget=budgets.get("badge"),
                    slot="badge",
                    name="header_badge_text",
                )
            else:
                painter.shape(
                    "round",
                    box["x"],
                    pill_y,
                    pill_w,
                    pill_h,
                    fill=params.get("badge_fill", "main"),
                    radius=0.5,
                    name="header_badge_bg",
                    background=True,
                )
                painter.text(
                    box["x"],
                    pill_y,
                    pill_w,
                    pill_h,
                    short_badge,
                    size=params.get("badge_size", "lead"),
                    color="white",
                    font="numeral",
                    bold=True,
                    align="center",
                    budget=budgets.get("badge"),
                    slot="badge",
                    name="header_badge_text",
                )
            title_x = box["x"] + pill_w + 0.12
            title_w = max(1.0, box["w"] - pill_w - 0.12)
        else:
            title_x = box["x"]
            title_w = box["w"]
        painter.text(
            title_x,
            box["y"] - 0.03,
            title_w,
            pill_h + 0.14,
            title,
            size=params.get("title_size", "title"),
            color=params.get("title_color", "main"),
            font="display",
            bold=True,
            align="left",
            anchor="middle",
            budget=budgets.get("title"),
            slot="title",
            name="header_title_text",
        )

        # Segmented horizontal line beneath header
        rule_y = box["y"] + pill_h + 0.11
        cap_w = min(0.32, box["w"] * 0.024)
        gap = 0.09
        main_start = box["x"] + cap_w + gap
        main_end = box["x"] + box["w"] - cap_w - gap

        painter.line(
            box["x"],
            rule_y,
            box["x"] + cap_w,
            rule_y,
            color="border_muted",
            width_pt=2.5,
            cap="rnd",
            name="header_rule_left",
        )
        painter.line(
            main_start,
            rule_y,
            main_end,
            rule_y,
            color="main",
            width_pt=2.5,
            cap="rnd",
            name="header_rule_main",
        )
        painter.line(
            main_end + gap,
            rule_y,
            box["x"] + box["w"],
            rule_y,
            color="border_muted",
            width_pt=2.5,
            cap="rnd",
            name="header_rule_right",
        )

    # Slide bottom accent strip (consistent across all content slides)
    if params.get("draw_bottom_bar", True):
        canvas = theme["canvas"]
        cw, ch = float(canvas["w_in"]), float(canvas["h_in"])
        bar_h = 0.10
        painter.shape(
            "rect",
            0.0,
            ch - bar_h,
            cw,
            bar_h,
            fill="main",
            name="slide_bottom_bar",
            background=True,
        )
        painter.shape(
            "triangle",
            cw - 0.36,
            ch - bar_h - 0.02,
            0.18,
            0.08,
            fill="white",
            flip_v=True,
            name="slide_bottom_notch",
            background=True,
        )

    return {"warnings": []}


@register_component("lead_banner")
def render_lead_banner(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render full-width lead statement banner supporting bullet points and `{{warn}}` markup."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    banner_style = params.get("banner_style", "light")
    if banner_style == "solid":
        painter.shape(
            "round",
            box["x"],
            box["y"],
            box["w"],
            box["h"],
            fill="main",
            radius=0.05,
            shadow={"color": "main", "alpha": 0.12, "blur_pt": 18, "dist_pt": 2},
            name="lead_banner_bg",
            background=True,
        )
        txt_color = "white"
        hl_color = "highlight_on_dark"
    else:
        painter.shape(
            "round",
            box["x"],
            box["y"],
            box["w"],
            box["h"],
            gradient=[(0.0, "surface_light", 0.75), (0.5, "white", 0.9), (1.0, "surface_light", 0.75)],
            angle=90,
            line="border_muted",
            line_w=0.6,
            radius=0.04,
            shadow={"color": "text_dark", "alpha": 0.06, "blur_pt": 18, "dist_pt": 2},
            name="lead_banner_bg",
            background=True,
        )
        txt_color = "text_dark"
        hl_color = "warn"

    raw_points = slot_data.get("points", [])
    points = [raw_points] if isinstance(raw_points, str) else list(raw_points)
    if points:
        painter.text(
            box["x"] + 0.10,
            box["y"] + 0.04,
            max(0.5, box["w"] - 0.20),
            max(0.3, box["h"] - 0.08),
            points,
            size=params.get("text_size", "lead"),
            color=txt_color,
            highlight=hl_color,
            font="body",
            bold=True,
            align="center" if banner_style == "solid" else "left",
            anchor="middle",
            bullet=None if banner_style == "solid" else params.get("bullet", "arrow"),
            line_spacing=1.18,
            budget=budgets.get("points"),
            slot="points",
            name="lead_banner_text",
        )

    return {"warnings": []}


@register_component("tag_conclusion_bar")
def render_tag_conclusion_bar(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render bottom tag-pill + pointer + conclusion statement strip."""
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
        radius=0.06,
        shadow={"color": "text_dark", "alpha": 0.07, "blur_pt": 16, "dist_pt": 2},
        name="conclusion_card_bg",
        background=True,
    )

    tag = slot_data.get("tag", "")
    tag_w = min(2.2, box["w"] * float(params.get("tag_w_ratio", 0.135))) if tag else 0.0
    if tag:
        painter.shape(
            "round",
            box["x"],
            box["y"],
            tag_w,
            box["h"],
            fill="main",
            radius=0.06,
            name="conclusion_tag_bg",
            background=True,
        )
        tri_w = 0.15
        tri_h = min(0.32, box["h"] * 0.5)
        painter.shape(
            "triangle",
            box["x"] + tag_w - 0.02,
            box["y"] + (box["h"] - tri_h) / 2.0,
            tri_w,
            tri_h,
            fill="main",
            rotation=90,
            name="conclusion_tag_ptr",
            background=True,
        )
        painter.text(
            box["x"] + 0.04,
            box["y"],
            tag_w - 0.08,
            box["h"],
            tag,
            size=params.get("tag_size", "lead"),
            color=params.get("tag_color", "highlight_on_dark"),
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("tag"),
            slot="tag",
            name="conclusion_tag_text",
        )

    text = slot_data.get("text", "")
    text_x = box["x"] + tag_w + 0.24
    painter.text(
        text_x,
        box["y"] + 0.04,
        max(0.5, box["x"] + box["w"] - text_x - 0.12),
        max(0.25, box["h"] - 0.08),
        text,
        size=params.get("text_size", "pill"),
        color="main",
        font="body",
        bold=True,
        align="left",
        anchor="middle",
        budget=budgets.get("text"),
        slot="text",
        name="conclusion_body_text",
    )

    return {"warnings": []}
