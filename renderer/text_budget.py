"""Unified text budget enforcement: wrapping, font shrinking, and truncation."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


@dataclass
class TextBudgetResult:
    """Evaluated text placement parameters after applying a slot's text_budget."""

    text: str
    font_size_pt: float
    estimated_lines: int
    overflowed: bool = False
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
