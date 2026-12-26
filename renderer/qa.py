"""Automated post-render QA checks (PRD 2.7).

Checks:
1. Bounds check: no shape exceeds the slide canvas boundaries.
2. Overlap check: no unexpected bounding-box collisions between sibling shapes.
3. Theme color audit: rendered hex colors match the declared theme palette.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class BBox:
    """Bounding box in inches."""

    name: str
    x: float
    y: float
    w: float
    h: float
    is_background: bool = False

    @property
    def x2(self) -> float:
        return self.x + self.w

    @property
    def y2(self) -> float:
        return self.y + self.h


@dataclass
class QAReport:
    """Aggregated QA results for a rendered slide."""

    passed: bool
    out_of_bounds: list[str] = field(default_factory=list)
    overlaps: list[str] = field(default_factory=list)
    non_theme_colors: list[str] = field(default_factory=list)


def check_bounds(
    boxes: list[BBox], canvas_w_in: float, canvas_h_in: float, tolerance_in: float = 0.01
) -> list[str]:
    """Return descriptions of any boxes extending outside canvas boundaries."""
    violations: list[str] = []
    for box in boxes:
        if (
            box.x < -tolerance_in
            or box.y < -tolerance_in
            or box.x2 > canvas_w_in + tolerance_in
            or box.y2 > canvas_h_in + tolerance_in
        ):
            violations.append(
                f"{box.name} ({box.x:.2f}, {box.y:.2f}, {box.x2:.2f}, {box.y2:.2f}) "
                f"exceeds canvas ({canvas_w_in:.2f} x {canvas_h_in:.2f})"
            )
    return violations


def check_overlaps(boxes: list[BBox], tolerance_in: float = 0.01) -> list[str]:
    """Return descriptions of overlapping non-background bounding boxes."""
    collisions: list[str] = []
    foreground = [b for b in boxes if not b.is_background]
    for i in range(len(foreground)):
        for j in range(i + 1, len(foreground)):
            a, b = foreground[i], foreground[j]
            x_overlap = min(a.x2, b.x2) - max(a.x, b.x)
            y_overlap = min(a.y2, b.y2) - max(a.y, b.y)
            if x_overlap > tolerance_in and y_overlap > tolerance_in:
                collisions.append(f"{a.name} overlaps {b.name}")
    return collisions


def check_theme_colors(rendered_hex_colors: list[str], theme: dict[str, Any]) -> list[str]:
    """Verify sampled hex colors all belong to the active theme palette."""
    allowed = {c.upper() for c in theme["colors"].values()}
    return [c for c in rendered_hex_colors if c.upper() not in allowed]


def run_qa(
    boxes: list[BBox],
    rendered_hex_colors: list[str],
    theme: dict[str, Any],
) -> QAReport:
    """Run all automated QA checks and return a QAReport."""
    oob = check_bounds(boxes, theme["canvas"]["w_in"], theme["canvas"]["h_in"])
    overlaps = check_overlaps(boxes)
    bad_colors = check_theme_colors(rendered_hex_colors, theme)
    return QAReport(
        passed=not (oob or overlaps or bad_colors),
        out_of_bounds=oob,
        overlaps=overlaps,
        non_theme_colors=bad_colors,
    )
