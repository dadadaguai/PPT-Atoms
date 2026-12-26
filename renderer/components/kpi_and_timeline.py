"""Universal data/metric grid, milestone timeline, and consulting comparison components."""

from __future__ import annotations

import math
from typing import Any

from . import register_component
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
        val_h = ch * 0.56
        painter.text(
            mx + 0.04,
            my + 0.02,
            cw - 0.08,
            val_h - 0.04,
            str(m.get("value", "")),
            size=params.get("value_size", "lead"),
            color="warn" if m.get("highlight", False) else "main",
            font="numeral",
            bold=True,
            align="center",
            budget=budgets.get("value"),
            slot=f"value_{idx + 1}",
            name=f"kpi_val_{idx + 1}",
        )
        painter.text(
            mx + 0.04,
            my + val_h,
            cw - 0.08,
            ch - val_h - 0.02,
            str(m.get("label", "")),
            size="caption",
            color="text_dark",
            font="body",
            bold=True,
            align="center",
            budget=budgets.get("label"),
            slot=f"label_{idx + 1}",
            name=f"kpi_lbl_{idx + 1}",
        )

    return {"warnings": []}
