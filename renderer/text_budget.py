"""Unified text budget enforcement: wrapping, font shrinking, and truncation."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

_MARKUP_RE = re.compile(r"\{\{(.*?)\}\}|\[\[(.*?)\]\]")


def strip_markup(text: str) -> str:
    """Remove `{{highlight}}` and `[[accent]]` inline markup delimiters."""
    return _MARKUP_RE.sub(lambda m: m.group(1) if m.group(1) is not None else m.group(2), text)


def _visual_units(text: str) -> float:
    """Estimate character width in CJK em-units (CJK/fullwidth=1.0, ASCII=0.55)."""
    units = 0.0
    for ch in text:
        if ord(ch) < 128:
            units += 0.55
        else:
            units += 1.0
    return units


@dataclass
class TextBudgetResult:
    """Evaluated text placement parameters after applying a slot's text_budget."""

    text: str
    font_size_pt: float
    estimated_lines: int
    overflowed: bool = False
    warnings: list[str] = field(default_factory=list)


@dataclass
class FitResult:
    """Geometry-aware text fit result used by `Painter.text`."""

    text: str
    font_size_pt: float
    needed_h_in: float
    fits: bool
    truncated: bool = False
    warnings: list[str] = field(default_factory=list)


def apply_text_budget(
    text: str,
    budget: dict[str, Any],
    base_font_size_pt: float,
    slot_name: str = "text",
) -> TextBudgetResult:
    """Apply `max_chars`, `chars_per_line`, and `overflow_strategy` to a slot's text."""
    max_chars = int(budget["max_chars"])
    chars_per_line = max(1, int(budget["chars_per_line"]))
    strategy = budget["overflow_strategy"]
    min_font_size = float(budget.get("min_font_size_pt", max(8.0, base_font_size_pt * 0.7)))

    length = len(text)
    estimated_lines = max(1, math.ceil(length / chars_per_line))
    if length <= max_chars:
        return TextBudgetResult(
            text=text,
            font_size_pt=base_font_size_pt,
            estimated_lines=estimated_lines,
            overflowed=False,
        )

    warnings: list[str] = []
    if strategy == "truncate_ellipsis":
        truncated = text[: max(1, max_chars - 1)] + "…"
        warnings.append(
            f"[{slot_name}] length {length} > max_chars {max_chars}; truncated with ellipsis."
        )
        return TextBudgetResult(
            text=truncated,
            font_size_pt=base_font_size_pt,
            estimated_lines=max(1, math.ceil(len(truncated) / chars_per_line)),
            overflowed=True,
            warnings=warnings,
        )

    if strategy == "shrink_font":
        ratio = max_chars / float(length)
        adjusted_size = max(min_font_size, round(base_font_size_pt * ratio, 1))
        warnings.append(
            f"[{slot_name}] length {length} > max_chars {max_chars}; "
            f"shrunk font from {base_font_size_pt}pt to {adjusted_size}pt."
        )
        return TextBudgetResult(
            text=text,
            font_size_pt=adjusted_size,
            estimated_lines=estimated_lines,
            overflowed=True,
            warnings=warnings,
        )

    if strategy == "wrap_more_lines":
        warnings.append(
            f"[{slot_name}] length {length} > max_chars {max_chars}; "
            f"wrapped across {estimated_lines} estimated lines."
        )
        return TextBudgetResult(
            text=text,
            font_size_pt=base_font_size_pt,
            estimated_lines=estimated_lines,
            overflowed=True,
            warnings=warnings,
        )

    raise ValueError(f"Unsupported overflow_strategy: {strategy}")


def _estimate_height_in(
    plain_text: str, avail_w_in: float, font_size_pt: float, line_spacing: float
) -> float:
    em_in = max(0.05, font_size_pt / 72.0)
    chars_per_line = max(1.0, avail_w_in / em_in)
    lines = 0
    for para in plain_text.split("\n"):
        if not para:
            lines += 1
        else:
            lines += max(1, math.ceil(_visual_units(para) / chars_per_line))
    line_h_in = em_in * max(1.05, line_spacing) * 1.15
    return lines * line_h_in


def fit_text(
    plain_text: str,
    avail_w_in: float,
    avail_h_in: float,
    budget: dict[str, Any] | None,
    base_font_size_pt: float,
    slot: str = "text",
    line_spacing: float = 1.0,
) -> FitResult:
    """Fit plain text within `(avail_w_in, avail_h_in)` honoring `budget` strategy."""
    working_text = plain_text
    font_size = float(base_font_size_pt)
    warnings: list[str] = []
    truncated = False

    strategy = (budget or {}).get("overflow_strategy", "shrink_font")
    if budget and strategy != "shrink_font":
        b_res = apply_text_budget(plain_text, budget, base_font_size_pt, slot_name=slot)
        working_text = b_res.text
        font_size = b_res.font_size_pt
        warnings.extend(b_res.warnings)
        if strategy == "truncate_ellipsis" and b_res.overflowed:
            truncated = True

    min_pt = float((budget or {}).get("min_font_size_pt", max(8.0, base_font_size_pt * 0.65)))
    needed_h = _estimate_height_in(working_text, avail_w_in, font_size, line_spacing)

    if needed_h > avail_h_in and strategy == "shrink_font":
        while needed_h > avail_h_in and font_size > min_pt:
            font_size = round(max(min_pt, font_size - 0.5), 1)
            needed_h = _estimate_height_in(working_text, avail_w_in, font_size, line_spacing)
        if font_size < base_font_size_pt:
            msg = f"[{slot}] geometry fit shrunk font from {base_font_size_pt}pt to {font_size}pt."
            if msg not in warnings:
                warnings.append(msg)
    elif budget and strategy == "shrink_font" and len(plain_text) > int(budget["max_chars"]):
        warnings.append(
            f"[{slot}] length {len(plain_text)} > max_chars {int(budget['max_chars'])}; fits box at {font_size}pt."
        )

    fits = needed_h <= avail_h_in + 0.08
    return FitResult(
        text=working_text,
        font_size_pt=font_size,
        needed_h_in=needed_h,
        fits=fits,
        truncated=truncated,
        warnings=warnings,
    )
