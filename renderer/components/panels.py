"""Panel card, pill stack, and badge row components."""

from __future__ import annotations

from typing import Any

from . import register_component
from ..pptx_helpers import Painter


def _draw_media_slot(
    painter: Painter,
    x: float,
    y: float,
    w: float,
    h: float,
    item: Any,
    idx: int,
    budget: dict[str, Any] | None,
) -> None:
    """Draw either a real image file or a clean dashed figure placeholder."""
    if isinstance(item, dict):
        path = item.get("path", "")
        label = item.get("label", f"示意图 {idx + 1}")
        caption = item.get("caption", "")
        fit_mode = item.get("fit", "contain")
    else:
        path = ""
        label = str(item)
        caption = ""
        fit_mode = "contain"

    cap_h = 0.28 if caption else 0.0
    img_h = max(0.3, h - cap_h)

    if path and painter.picture(path, x, y, w, img_h, name=f"media_img_{idx + 1}", fit=fit_mode):
        pass
    else:
        is_placeholder = len(label.strip()) <= 18 and any(
            kw in label for kw in ("示意图", "配图", "图例", "图片", "Figure", "Diagram", "Chart")
        )
        if is_placeholder:
            painter.record_placeholder(label)
        painter.shape(
            "round",
            x,
            y,
            w,
            img_h,
            fill="surface_light" if is_placeholder else "bg_tint",
            line="light" if is_placeholder else "border_muted",
            line_w=0.9 if is_placeholder else 0.6,
            dash="dash" if is_placeholder else None,
            radius=0.04,
            name=f"media_ph_{idx + 1}",
            background=True,
        )
        painter.text(
            x + 0.08,
            y + 0.04,
            max(0.2, w - 0.16),
            max(0.2, img_h - 0.08),
            label,
            size="caption" if is_placeholder else "body",
            color="text_mid" if is_placeholder else "text_dark",
            font="body",
            bold=False,
            align="center",
            anchor="middle",
            budget=budget,
            slot=f"media_{idx + 1}",
            name=f"media_label_{idx + 1}",
            role="micro" if is_placeholder else "body",
        )

    if caption:
        painter.text(
            x,
            y + img_h + 0.02,
            w,
            cap_h - 0.02,
            caption,
            size="caption",
            color="text_dark",
            font="body",
            bold=True,
            align="center",
            anchor="middle",
            budget=budget,
            slot=f"caption_{idx + 1}",
            name=f"media_cap_{idx + 1}",
            role="micro",
        )


@register_component("panel_card")
def render_panel_card(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Versatile academic panel card with optional header, media row, points, callout, and footer."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})

    # Optional outer white card shell
    if params.get("show_card_bg", True):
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
            name="panel_bg",
            background=True,
        )

    pad = float(params.get("padding_in", 0.14))
    cur_y = box["y"]
    inner_x = box["x"] + pad
    inner_w = max(0.4, box["w"] - 2 * pad)

    # 1) Optional Header Bar (solid | tint | gradient | corner_tab)
    header_text = slot_data.get("header")
    if header_text:
        has_body = any(slot_data.get(k) for k in ("media", "points", "callout", "footer_note"))
        hh = box["h"] if not has_body else min(0.62, box["h"] * float(params.get("header_h_ratio", 0.15)))
        h_style = params.get("header_style", "tint")
        if h_style == "corner_tab":
            hh = min(0.48, box["h"] * 0.24)
            tab_w = min(2.2, max(1.3, box["w"] * 0.20))
            painter.shape(
                "round",
                box["x"],
                cur_y,
                tab_w,
                hh,
                fill="main",
                radius=0.14,
                name="panel_hdr_tab",
                background=True,
            )
            painter.text(
                box["x"] + 0.08,
                cur_y + 0.02,
                tab_w - 0.16,
                hh - 0.04,
                header_text,
                size=params.get("header_size", "pill"),
                color="white",
                font="display",
                bold=True,
                align="center",
                budget=budgets.get("header"),
                slot="header",
                name="panel_hdr_text",
            )
            cur_y += hh + 0.08
        else:
            if h_style in ("solid", "warn_solid"):
                painter.shape(
                    "round_top",
                    box["x"],
                    cur_y,
                    box["w"],
                    hh,
                    fill="warn" if h_style == "warn_solid" else "main",
                    radius=0.05,
                    name="panel_hdr_bg",
                    background=True,
                )
                h_color = params.get("header_text_color", "white" if h_style == "warn_solid" else "highlight_on_dark")
            elif h_style == "gradient":
                painter.shape(
                    "rect",
                    box["x"],
                    cur_y,
                    box["w"],
                    hh,
                    gradient=[(0.0, "main", 1.0), (0.7, "mid", 0.9), (1.0, "light", 0.7)],
                    angle=0,
                    name="panel_hdr_bg",
                    background=True,
                )
                h_color = "white"
            else:
                painter.shape(
                    "round_top",
                    box["x"],
                    cur_y,
                    box["w"],
                    hh,
                    fill="bg_tint",
                    radius=0.05,
                    name="panel_hdr_bg",
                    background=True,
                )
                h_color = "main"

            painter.text(
                inner_x,
                cur_y + 0.03,
                inner_w,
                hh - 0.06,
                header_text,
                size=params.get("header_size", "pill"),
                color=h_color,
                font="display",
                bold=True,
                align=params.get("header_align", "center"),
                budget=budgets.get("header"),
                slot="header",
                name="panel_hdr_text",
            )
            cur_y += hh + 0.10
    else:
        cur_y += pad

    # Reserve space at bottom for footer_note if present
    footer_note = slot_data.get("footer_note")
    footer_h = 0.0
    if footer_note:
        footer_h = min(0.75, max(0.46, box["h"] * float(params.get("footer_h_ratio", 0.15))))
    bottom_limit = box["y"] + box["h"] - pad - (footer_h + 0.08 if footer_note else 0.0)

    # Reserve space for points / callout below media
    points = slot_data.get("points", [])
    callout = slot_data.get("callout")
    media = list(slot_data.get("media", []))

    has_text_below = bool(points or callout)
    media_h = 0.0
    if media:
        avail_body = max(0.5, bottom_limit - cur_y)
        if has_text_below:
            media_h = avail_body * float(params.get("media_h_ratio", 0.52))
        else:
            media_h = avail_body

        n_m = len(media)
        gap_m = 0.12
        if params.get("media_layout", "row") == "column":
            mh_each = (media_h - gap_m * (n_m - 1)) / n_m
            for idx, item in enumerate(media):
                my = cur_y + idx * (mh_each + gap_m)
                _draw_media_slot(painter, inner_x, my, inner_w, mh_each, item, idx, budgets.get("media"))
        else:
            mw = (inner_w - gap_m * (n_m - 1)) / n_m
            for idx, item in enumerate(media):
                mx = inner_x + idx * (mw + gap_m)
                _draw_media_slot(painter, mx, cur_y, mw, media_h, item, idx, budgets.get("media"))

        cur_y += media_h + 0.08
        if params.get("show_arrows_below_media", False) and has_text_below and params.get("media_layout", "row") == "row":
            ah = 0.16
            aw = 0.18
            for idx in range(n_m):
                ax = inner_x + idx * (mw + gap_m) + (mw - aw) / 2.0
                painter.shape(
                    "down_arrow",
                    ax,
                    cur_y - 0.02,
                    aw,
                    ah,
                    gradient=[(0.0, "light", 0.2), (1.0, "main", 0.7)],
                    angle=90,
                    name=f"media_arrow_{idx + 1}",
                    background=True,
                )
            cur_y += ah + 0.04

    # Optional bullet points
    callout_reserve = min(1.10, max(0.62, (bottom_limit - cur_y) * 0.30)) if (callout and points) else 0.0
    if points:
        pts_list = [points] if isinstance(points, str) else list(points)
        pts_h = max(0.35, bottom_limit - cur_y - (callout_reserve + 0.10 if callout else 0.0))
        if params.get("points_divider", False) and media:
            painter.line(
                inner_x,
                cur_y - 0.03,
                inner_x + inner_w,
                cur_y - 0.03,
                color="border_muted",
                width_pt=0.75,
                name="points_divider",
            )
        painter.text(
            inner_x,
            cur_y,
            inner_w,
            pts_h,
            pts_list,
            size=params.get("body_size", "body"),
            color="text_dark",
            font="body",
            bold=bool(params.get("points_bold", False)),
            align=params.get("points_align", "left"),
            anchor=params.get("points_anchor", "top"),
            bullet=params.get("bullet", "arrow") if not params.get("numbered", False) else None,
            numbered=bool(params.get("numbered", False)),
            line_spacing=1.22,
            budget=budgets.get("points"),
            slot="points",
            name="panel_points",
        )
        cur_y += pts_h + 0.10

    # Optional tinted callout box
    if callout:
        ch = min(callout_reserve, max(0.4, bottom_limit - cur_y)) if points else max(0.4, bottom_limit - cur_y)
        c_list = [callout] if isinstance(callout, str) else list(callout)
        painter.shape(
            "rect",
            inner_x,
            cur_y,
            inner_w,
            ch,
            fill="bg_tint",
            alpha=0.55,
            line="main",
            line_w=0.9,
            dash="lgDash",
            name="callout_bg",
            background=True,
        )
        painter.text(
            inner_x + 0.08,
            cur_y + 0.04,
            max(0.3, inner_w - 0.16),
            max(0.25, ch - 0.08),
            c_list,
            size=params.get("body_size", "body"),
            color="text_dark",
            font="body",
            bold=False,
            align="left",
            anchor="middle",
            bullet=params.get("callout_bullet", "arrow"),
            line_spacing=1.15,
            budget=budgets.get("callout"),
            slot="callout",
            name="callout_text",
        )

    # Optional bottom footer strip inside card
    if footer_note:
        fy = box["y"] + box["h"] - pad - footer_h
        f_style = params.get("footer_style", "tint")
        if f_style == "solid":
            painter.shape(
                "round",
                inner_x,
                fy,
                inner_w,
                footer_h,
                fill="main",
                radius=0.15,
                name="panel_footer_bg",
                background=True,
            )
            f_color = params.get("footer_text_color", "highlight_on_dark")
        else:
            painter.shape(
                "rect",
                inner_x,
                fy,
                inner_w,
                footer_h,
                fill="bg_tint",
                name="panel_footer_bg",
                background=True,
            )
            f_color = "text_dark"

        painter.text(
            inner_x + 0.10,
            fy + 0.03,
            max(0.3, inner_w - 0.20),
            max(0.25, footer_h - 0.06),
            footer_note,
            size=params.get("footer_size", "pill"),
            color=f_color,
            font="body",
            bold=True,
            align="center",
            anchor="middle",
            budget=budgets.get("footer_note"),
            slot="footer_note",
            name="panel_footer_text",
        )

    return {"warnings": []}


@register_component("pill_stack")
def render_pill_stack(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render vertical stack of white pill cards + bottom solid highlight summary box."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    pills = list(slot_data.get("pills", []))
    highlight_box = slot_data.get("highlight_box", "")

    gap = 0.16
    hl_ratio = float(params.get("highlight_h_ratio", 0.39)) if highlight_box else 0.0
    hl_h = box["h"] * hl_ratio
    pills_area_h = box["h"] - (hl_h + gap if highlight_box else 0.0)

    if pills:
        n = len(pills)
        ph = (pills_area_h - gap * (n - 1)) / n
        uniform_pill_pt = painter.uniform_font_size(
            pills, max(0.3, box["w"] - 0.32), max(0.25, ph - 0.08), size=params.get("pill_size", "lead"), budget=budgets.get("pills")
        )
        for idx, text in enumerate(pills):
            py = box["y"] + idx * (ph + gap)
            painter.shape(
                "round",
                box["x"],
                py,
                box["w"],
                ph,
                fill="white",
                line="border_muted",
                line_w=0.6,
                radius=0.14,
                shadow={"color": "text_dark", "alpha": 0.08, "blur_pt": 14, "dist_pt": 2},
                name=f"pill_item_bg_{idx + 1}",
                background=True,
            )
            painter.text(
                box["x"] + 0.16,
                py + 0.04,
                max(0.3, box["w"] - 0.32),
                max(0.25, ph - 0.08),
                text,
                size=uniform_pill_pt,
                color="text_dark",
                font="body",
                bold=True,
                align="center",
                anchor="middle",
                budget=budgets.get("pills"),
                slot=f"pill_{idx + 1}",
                name=f"pill_item_txt_{idx + 1}",
                group="pill_stack_items",
            )

    if highlight_box:
        hy = box["y"] + box["h"] - hl_h
        painter.shape(
            "round",
            box["x"],
            hy,
            box["w"],
            hl_h,
            fill="main",
            radius=0.08,
            shadow={"color": "main", "alpha": 0.14, "blur_pt": 16, "dist_pt": 2},
            name="pill_highlight_bg",
            background=True,
        )
        hl_lines = [highlight_box] if isinstance(highlight_box, str) else list(highlight_box)
        painter.text(
            box["x"] + 0.14,
            hy + 0.10,
            max(0.3, box["w"] - 0.28),
            max(0.3, hl_h - 0.20),
            hl_lines,
            size=params.get("highlight_size", "body"),
            color=params.get("highlight_text_color", "white"),
            highlight=params.get("highlight_markup_color", "highlight_on_dark"),
            font="body",
            bold=True,
            align="left",
            anchor="middle",
            bullet="arrow",
            line_spacing=1.22,
            budget=budgets.get("highlight_box"),
            slot="highlight_box",
            name="pill_highlight_txt",
        )

    return {"warnings": []}


@register_component("badge_rows")
def render_badge_rows(
    painter: Painter,
    box: dict[str, float],
    theme: dict[str, Any],
    component: dict[str, Any],
    slot_data: dict[str, Any],
) -> dict[str, Any]:
    """Render outer white card containing stacked [badge_pill | description] rows."""
    params = component.get("params", {})
    budgets = component.get("text_budget", {})
    rows = list(slot_data.get("rows", []))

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
        name="badge_rows_bg",
        background=True,
    )

    if not rows:
        return {"warnings": []}

    pad_x, pad_y = 0.24, 0.20
    inner_h = box["h"] - 2 * pad_y
    n = len(rows)
    row_h = min(1.28, inner_h / max(n, 1) * 0.86)
    gap = (inner_h - n * row_h) / max(n - 1, 1) if n > 1 else 0.0
    max_badge_len = max((len(str(r.get("badge", ""))) for r in rows), default=0)
    if max_badge_len <= 3:
        badge_w = min(0.76, box["w"] * 0.08)
    else:
        badge_w = min(
            2.0,
            max(
                min(1.36, box["w"] * 0.28),
                box["w"] * float(params.get("badge_w_ratio", 0.13)),
            ),
        )
    badge_h = min(0.48, row_h * 0.62)
    desc_x = box["x"] + pad_x + badge_w + 0.22
    desc_w = max(0.5, box["x"] + box["w"] - pad_x - desc_x)
    full_descs = [
        f"{r.get('title', '')}：{r.get('description', '')}"
        if r.get("title") and r.get("description")
        else (r.get("title") or r.get("description", ""))
        for r in rows
    ]
    uniform_badge_pt = painter.uniform_font_size(
        [str(r.get("badge", "")) for r in rows],
        badge_w - 0.08,
        badge_h,
        size=params.get("badge_size", "pill"),
        budget=budgets.get("badge"),
    )
    uniform_desc_pt = painter.uniform_font_size(
        full_descs,
        desc_w,
        max(0.32, row_h - 0.04),
        size=params.get("desc_size", "pill"),
        budget=budgets.get("description"),
        line_spacing=1.22,
    )

    for idx, row in enumerate(rows):
        ry = box["y"] + pad_y + idx * (row_h + gap)
        by = ry + (row_h - badge_h) / 2.0
        badge_txt = row.get("badge", "")
        title_txt = row.get("title", "")
        full_desc = full_descs[idx]

        painter.shape(
            "round",
            box["x"] + pad_x,
            by,
            badge_w,
            badge_h,
            gradient=[(0.0, "main", 1.0), (1.0, "mid", 1.0)],
            angle=0,
            radius=0.25,
            name=f"row_badge_bg_{idx + 1}",
            background=True,
        )
        painter.text(
            box["x"] + pad_x + 0.04,
            by,
            badge_w - 0.08,
            badge_h,
            badge_txt,
            size=uniform_badge_pt,
            color="white",
            font="display",
            bold=True,
            align="center",
            budget=budgets.get("badge"),
            slot=f"badge_{idx + 1}",
            name=f"row_badge_txt_{idx + 1}",
            group="badge_pills",
        )

        painter.text(
            desc_x,
            ry + 0.02,
            desc_w,
            max(0.32, row_h - 0.04),
            full_desc,
            size=uniform_desc_pt,
            color="text_dark",
            font="body",
            bold=not bool(title_txt and len(full_desc) > 28),
            align="left",
            anchor="middle",
            line_spacing=1.22,
            budget=budgets.get("description"),
            slot=f"description_{idx + 1}",
            name=f"row_desc_txt_{idx + 1}",
            group="badge_descriptions",
        )

        if idx < n - 1 and gap > 0.04:
            div_y = ry + row_h + gap / 2.0
            painter.line(
                box["x"] + pad_x,
                div_y,
                box["x"] + box["w"] - pad_x,
                div_y,
                color="border_muted",
                width_pt=0.6,
                name=f"row_div_{idx + 1}",
            )

    return {"warnings": []}
