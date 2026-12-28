"""Automated post-render QA checks (PRD 2.7 + Typography, Density & Deck Consistency).

Checks:
1. Bounds check: no shape exceeds the slide canvas boundaries.
2. Overlap check: no unexpected bounding-box collisions between sibling shapes.
3. Theme color audit: rendered hex colors match the declared theme palette.
4. Typography audit: content readability floor (>= 12pt), non-cover ceiling (<= 32pt),
   and uniform sibling font sizes within the same component group.
5. Density & balance audit: detects hollow/top-heavy large text cards and severe
   imbalance across sibling columns in the same row.
6. Deck consistency audit (`run_deck_qa`): verifies consistent `section_header`
   variant across slides and aggregates deck-wide quality diagnostics.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
import re
from typing import Any

CONTENT_MIN_FONT_PT = 12.0
CONTENT_MAX_FONT_PT = 32.0
HOLLOW_WARN_FILL_RATIO = 0.22
HOLLOW_SEVERE_FILL_RATIO = 0.15
MIN_HOLLOW_AREA_RATIO = 0.12
SIBLING_FONT_TOLERANCE_PT = 1.5
SIBLING_BALANCE_MAX_RATIO = 2.5

_DISPLAY_RENDER_FNS = {
    "cover_hero",
    "banner_cover_hero",
    "section_divider",
    "toc_sidebar",
}

_NON_BODY_RENDER_FNS = {
    "cover_hero",
    "banner_cover_hero",
    "affiliation_footer",
    "toc_sidebar",
    "section_header",
    "lead_banner",
    "tag_conclusion_bar",
    "section_divider",
    "chevron_banner_steps",
}

_TEXT_DENSITY_RENDER_FNS = {
    "panel_card",
    "badge_rows",
    "chronicle_columns",
    "pros_cons_split",
    "arrow_pair_rows",
    "pill_stack",
    "numbered_callout_list",
    "grid_cards",
    "comparison_table",
    "lifecycle_stages",
    "vertical_timeline",
    "timeline_milestones",
}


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
class TextRecord:
    """Captured typography and fit telemetry for one rendered textbox."""

    region: str
    component_id: str
    render_fn: str
    name: str
    slot: str
    x: float
    y: float
    w: float
    h: float
    font_size_pt: float
    base_font_size_pt: float
    needed_h_in: float
    avail_h_in: float
    char_count: int
    group: str | None = None
    role: str = "body"


@dataclass
class RegionRecord:
    """Captured geometry for one rendered layout region."""

    name: str
    component_id: str
    render_fn: str
    x: float
    y: float
    w: float
    h: float


@dataclass
class QAReport:
    """Aggregated QA results for a rendered slide."""

    passed: bool
    out_of_bounds: list[str] = field(default_factory=list)
    overlaps: list[str] = field(default_factory=list)
    non_theme_colors: list[str] = field(default_factory=list)
    font_issues: list[str] = field(default_factory=list)
    hollow_regions: list[str] = field(default_factory=list)
    severe_hollow_regions: list[str] = field(default_factory=list)
    imbalanced_siblings: list[str] = field(default_factory=list)
    placeholder_leaks: list[str] = field(default_factory=list)
    navigation_warnings: list[str] = field(default_factory=list)
    region_metrics: list[dict[str, Any]] = field(default_factory=list)

    @property
    def strict_passed(self) -> bool:
        """True when structural QA, typography bounds, and anti-hollow checks all pass."""
        return (
            self.passed
            and not self.font_issues
            and not self.severe_hollow_regions
        )


@dataclass
class DeckQAReport:
    """Deck-level quality audit aggregated across all slides."""

    passed: bool
    strict_passed: bool
    total_slides: int
    header_variants_used: list[str] = field(default_factory=list)
    header_inconsistency: str | None = None
    font_issues: list[str] = field(default_factory=list)
    hollow_regions: list[str] = field(default_factory=list)
    severe_hollow_regions: list[str] = field(default_factory=list)
    imbalanced_siblings: list[str] = field(default_factory=list)
    placeholder_leaks: list[str] = field(default_factory=list)
    navigation_warnings: list[str] = field(default_factory=list)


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


def check_typography(
    text_records: list[TextRecord],
    region_records: list[RegionRecord] | None = None,
) -> list[str]:
    """Check 12-32pt presentation readability bounds and sibling group font uniformity."""
    issues: list[str] = []
    groups: dict[tuple[str, str], list[TextRecord]] = defaultdict(list)
    panel_pts_by_region: dict[str, float] = {}

    for rec in text_records:
        if rec.char_count == 0:
            continue
        is_display = rec.role in ("cover", "display", "numeral") or rec.render_fn in _DISPLAY_RENDER_FNS
        is_micro = rec.role == "micro" or rec.slot in ("subtitle", "caption", "kicker")

        if not is_micro and rec.font_size_pt < CONTENT_MIN_FONT_PT:
            issues.append(
                f"{rec.region}:{rec.name} font {rec.font_size_pt:.1f}pt < {CONTENT_MIN_FONT_PT:.0f}pt readability floor"
            )
        if not is_display and rec.font_size_pt > CONTENT_MAX_FONT_PT:
            issues.append(
                f"{rec.region}:{rec.name} font {rec.font_size_pt:.1f}pt > {CONTENT_MAX_FONT_PT:.0f}pt content ceiling"
            )
        if rec.group:
            groups[(rec.region, rec.group)].append(rec)
        if rec.render_fn == "panel_card" and rec.name == "panel_points":
            panel_pts_by_region[rec.region] = rec.font_size_pt

    for (region, group), recs in groups.items():
        if len(recs) < 2:
            continue
        sizes = [r.font_size_pt for r in recs]
        lo, hi = min(sizes), max(sizes)
        if hi - lo > SIBLING_FONT_TOLERANCE_PT:
            issues.append(
                f"{region}.{group} inconsistent sibling font sizes ({lo:.1f}pt..{hi:.1f}pt)"
            )

    # Check cross-region font consistency across same-row panel_cards (e.g. L36 / L22 / composed columns)
    if region_records and len(panel_pts_by_region) >= 2:
        panel_regs = [r for r in region_records if r.name in panel_pts_by_region]
        visited: set[int] = set()
        for i, ri in enumerate(panel_regs):
            if i in visited:
                continue
            row_regs = [ri]
            visited.add(i)
            for j in range(i + 1, len(panel_regs)):
                if j in visited:
                    continue
                rj = panel_regs[j]
                if abs(ri.y - rj.y) < 0.25 and abs(ri.h - rj.h) < 0.35:
                    row_regs.append(rj)
                    visited.add(j)
            if len(row_regs) >= 2:
                pts = [panel_pts_by_region[r.name] for r in row_regs]
                if max(pts) - min(pts) > SIBLING_FONT_TOLERANCE_PT:
                    desc = ", ".join(f"{r.name}={panel_pts_by_region[r.name]:.1f}pt" for r in row_regs)
                    issues.append(f"Row sibling panel_card font mismatch ({desc})")

    return issues


def check_density_and_balance(
    region_records: list[RegionRecord],
    text_records: list[TextRecord],
    picture_regions: set[str],
    theme: dict[str, Any],
) -> tuple[list[str], list[str], list[str], list[dict[str, Any]]]:
    """Detect hollow/sparse large text containers and imbalanced sibling columns."""
    ca = theme["content_area"]
    content_area_sq = max(1e-4, (ca["x1"] - ca["x0"]) * (ca["y1"] - ca["y0"]))

    recs_by_region: dict[str, list[TextRecord]] = defaultdict(list)
    for rec in text_records:
        recs_by_region[rec.region].append(rec)

    hollow_warn: list[str] = []
    hollow_severe: list[str] = []
    region_metrics: list[dict[str, Any]] = []
    density_entries: list[tuple[RegionRecord, float]] = []

    for reg in region_records:
        if reg.render_fn in _NON_BODY_RENDER_FNS:
            continue
        area_ratio = (reg.w * reg.h) / content_area_sq
        reg_texts = recs_by_region.get(reg.name, [])
        body_texts = [
            r
            for r in reg_texts
            if not any(tok in r.name for tok in ("_hdr", "header_", "footer_", "media_cap_", "media_label_"))
            and r.avail_h_in >= 0.25
        ]
        all_pts = [r.font_size_pt for r in reg_texts if r.char_count > 0]
        total_chars = sum(r.char_count for r in reg_texts)

        fill_ratio: float | None = None
        if body_texts:
            denom = sum(r.avail_h_in * max(r.w, 0.1) for r in body_texts)
            numer = sum(min(r.needed_h_in, r.avail_h_in) * max(r.w, 0.1) for r in body_texts)
            fill_ratio = round(numer / max(1e-4, denom), 3)

        metric = {
            "region": reg.name,
            "component_id": reg.component_id,
            "area_ratio": round(area_ratio, 3),
            "text_fill_ratio": fill_ratio,
            "char_count": total_chars,
            "min_font_pt": min(all_pts) if all_pts else None,
            "max_font_pt": max(all_pts) if all_pts else None,
        }
        region_metrics.append(metric)

        if (
            reg.render_fn in _TEXT_DENSITY_RENDER_FNS
            and reg.name not in picture_regions
            and area_ratio >= MIN_HOLLOW_AREA_RATIO
            and fill_ratio is not None
        ):
            density_entries.append((reg, fill_ratio))
            if fill_ratio < HOLLOW_SEVERE_FILL_RATIO:
                msg = (
                    f"{reg.name} ({reg.component_id}) area={area_ratio * 100:.0f}% "
                    f"text_fill={fill_ratio * 100:.0f}% (<{HOLLOW_SEVERE_FILL_RATIO * 100:.0f}% severe hollow)"
                )
                hollow_severe.append(msg)
                hollow_warn.append(msg)
            elif fill_ratio < HOLLOW_WARN_FILL_RATIO:
                hollow_warn.append(
                    f"{reg.name} ({reg.component_id}) area={area_ratio * 100:.0f}% "
                    f"text_fill={fill_ratio * 100:.0f}% (<{HOLLOW_WARN_FILL_RATIO * 100:.0f}% sparse)"
                )

    # Check density balance among sibling regions aligned on the same horizontal row
    imbalanced: list[str] = []
    visited: set[int] = set()
    for i, (reg_i, fill_i) in enumerate(density_entries):
        if i in visited:
            continue
        row_group = [(reg_i, fill_i)]
        visited.add(i)
        for j in range(i + 1, len(density_entries)):
            if j in visited:
                continue
            reg_j, fill_j = density_entries[j]
            if abs(reg_i.y - reg_j.y) < 0.25 and abs(reg_i.h - reg_j.h) < 0.35:
                row_group.append((reg_j, fill_j))
                visited.add(j)
        if len(row_group) >= 2:
            fills = [f for _, f in row_group]
            max_f, min_f = max(fills), min(fills)
            if max_f >= 0.32 and min_f < 0.20 and (max_f / max(min_f, 0.03)) >= SIBLING_BALANCE_MAX_RATIO:
                names = ", ".join(f"{r.name}={f * 100:.0f}%" for r, f in row_group)
                imbalanced.append(f"Row sibling density imbalance ({names})")

    return hollow_warn, hollow_severe, imbalanced, region_metrics


def run_qa(
    boxes: list[BBox],
    rendered_hex_colors: list[str],
    theme: dict[str, Any],
    *,
    text_records: list[TextRecord] | None = None,
    region_records: list[RegionRecord] | None = None,
    picture_regions: set[str] | None = None,
    placeholder_leaks: list[str] | None = None,
) -> QAReport:
    """Run all automated QA checks (geometry, theme colors, typography, and density)."""
    oob = check_bounds(boxes, theme["canvas"]["w_in"], theme["canvas"]["h_in"])
    overlaps = check_overlaps(boxes)
    bad_colors = check_theme_colors(rendered_hex_colors, theme)

    t_recs = text_records or []
    r_recs = region_records or []
    font_issues = check_typography(t_recs, r_recs) if t_recs else []
    hollow_warn, hollow_severe, imbalanced, metrics = (
        check_density_and_balance(r_recs, t_recs, picture_regions or set(), theme)
        if r_recs
        else ([], [], [], [])
    )

    return QAReport(
        passed=not (oob or overlaps or bad_colors),
        out_of_bounds=oob,
        overlaps=overlaps,
        non_theme_colors=bad_colors,
        font_issues=font_issues,
        hollow_regions=hollow_warn,
        severe_hollow_regions=hollow_severe,
        imbalanced_siblings=imbalanced,
        placeholder_leaks=list(placeholder_leaks or []),
        region_metrics=metrics,
    )


def run_deck_qa(slide_results: list[Any]) -> DeckQAReport:
    """Aggregate slide QA reports and validate cross-slide style consistency."""
    variants: list[str] = []
    toc_indices: list[int] = []
    chapter_tokens: set[str] = set()
    has_section_divider = False
    font_issues: list[str] = []
    hollow_regions: list[str] = []
    severe_hollow: list[str] = []
    imbalanced: list[str] = []
    placeholders: list[str] = []
    all_passed = True
    all_strict = True

    for idx, res in enumerate(slide_results, 1):
        hv = getattr(res, "header_variant", None)
        if hv:
            variants.append(hv)
        t_idx = getattr(res, "toc_active_index", None)
        if t_idx is not None:
            toc_indices.append(int(t_idx))
        if getattr(res, "is_section_divider", False):
            has_section_divider = True
        s_badge = getattr(res, "section_badge", None)
        if s_badge:
            m = re.match(r"^0*(\d+)|^([一二三四五六七八九十])", str(s_badge).strip())
            if m:
                chapter_tokens.add(m.group(1) or m.group(2))
        qa: QAReport | None = getattr(res, "qa_report", None)
        if qa is None:
            continue
        if not qa.passed or getattr(res, "text_overflows", []):
            all_passed = False
            all_strict = False
        if not qa.strict_passed:
            all_strict = False
        font_issues.extend(f"slide {idx}: {m}" for m in qa.font_issues)
        hollow_regions.extend(f"slide {idx}: {m}" for m in qa.hollow_regions)
        severe_hollow.extend(f"slide {idx}: {m}" for m in qa.severe_hollow_regions)
        imbalanced.extend(f"slide {idx}: {m}" for m in qa.imbalanced_siblings)
        placeholders.extend(f"slide {idx}: {m}" for m in qa.placeholder_leaks)

    unique_variants = list(dict.fromkeys(variants))
    header_inconsistency: str | None = None
    if len(unique_variants) > 1:
        header_inconsistency = (
            f"Inconsistent section_header variants across deck: {unique_variants}. "
            "Set deck_style.header_variant to keep all content headers unified."
        )
        all_strict = False

    navigation_warnings: list[str] = []
    has_later_transition = has_section_divider or any(i > 0 for i in toc_indices)
    if 0 in toc_indices and len(chapter_tokens) >= 2 and not has_later_transition:
        navigation_warnings.append(
            "Opening TOC highlights chapter 1 (active_index=0) across multiple chapters without subsequent "
            "transition slides; either insert L02_toc_sidebar (active_index=1, 2, ...) or L35_section_divider "
            "before later chapters, or set active_index=-1 for an equal overview TOC."
        )

    return DeckQAReport(
        passed=all_passed,
        strict_passed=all_strict,
        total_slides=len(slide_results),
        header_variants_used=unique_variants,
        header_inconsistency=header_inconsistency,
        font_issues=font_issues,
        hollow_regions=hollow_regions,
        severe_hollow_regions=severe_hollow,
        imbalanced_siblings=imbalanced,
        placeholder_leaks=placeholders,
        navigation_warnings=navigation_warnings,
    )
