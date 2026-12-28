"""Core PPT-Atoms rendering engine.

Fixed public interface (PRD 2.5):
- render_page(theme_id, layout_id, content, out_path) -> RenderResult
- render_deck(theme_id, pages, base_template, out_path) -> list[RenderResult]
"""

from __future__ import annotations

import importlib
import json
import os
import pkgutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .components import get_component_renderer
from .pptx_helpers import Painter, resolve_theme_ref
from .qa import DeckQAReport, QAReport, run_deck_qa, run_qa


def _find_data_root() -> Path:
    """Resolve the atom library root across git clone, editable install, zip skill, or wheel install."""
    env_root = os.environ.get("PPT_ATOMS_ROOT")
    if env_root and (Path(env_root) / "themes").is_dir():
        return Path(env_root).resolve()
    local_root = Path(__file__).resolve().parent.parent
    if (local_root / "themes").is_dir():
        return local_root
    shared_root = Path(sys.prefix) / "share" / "ppt-atoms"
    if (shared_root / "themes").is_dir():
        return shared_root
    return local_root


REPO_ROOT = _find_data_root()
SCHEMAS_DIR = REPO_ROOT / "schemas"
THEMES_DIR = REPO_ROOT / "themes"
COMPONENTS_DIR = REPO_ROOT / "components"
LAYOUTS_DIR = REPO_ROOT / "layouts"

_COMPONENTS_LOADED = False


def _ensure_components_loaded() -> None:
    """Import all modules under `renderer.components` so decorators register."""
    global _COMPONENTS_LOADED
    if _COMPONENTS_LOADED:
        return
    import renderer.components as comp_pkg

    for mod_info in pkgutil.iter_modules(comp_pkg.__path__):
        importlib.import_module(f"renderer.components.{mod_info.name}")
    _COMPONENTS_LOADED = True


@dataclass
class RenderResult:
    """Structured result returned by render_page."""

    ok: bool
    warnings: list[str] = field(default_factory=list)
    shapes_added: int = 0
    out_path: str | None = None
    qa_report: QAReport | None = None
    text_overflows: list[str] = field(default_factory=list)
    header_variant: str | None = None
    toc_active_index: int | None = None
    section_badge: str | None = None
    is_section_divider: bool = False


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Required JSON file not found: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_theme(theme_id: str) -> dict[str, Any]:
    """Load a theme definition by id."""
    return _load_json(THEMES_DIR / f"{theme_id}.json")


def load_layout(layout_id: str) -> dict[str, Any]:
    """Load a layout definition by id."""
    return _load_json(LAYOUTS_DIR / f"{layout_id}.json")


def load_component(component_id: str) -> dict[str, Any]:
    """Load a component definition by id."""
    return _load_json(COMPONENTS_DIR / f"{component_id}.json")


def validate_against_schema(instance: dict[str, Any], schema: dict[str, Any]) -> None:
    """Validate a JSON payload against a JSON Schema (requires `jsonschema`)."""
    try:
        import jsonschema
    except ImportError as exc:
        raise RuntimeError(
            "jsonschema is required for validation. Install dependencies via `pip install -e .`."
        ) from exc

    jsonschema.validate(instance=instance, schema=schema)


def resolve_region_inches(
    region: dict[str, float], content_area: dict[str, float]
) -> dict[str, float]:
    """Convert a 0-1 relative region into absolute slide coordinates (inches)."""
    area_w = content_area["x1"] - content_area["x0"]
    area_h = content_area["y1"] - content_area["y0"]
    return {
        "x": content_area["x0"] + region["x"] * area_w,
        "y": content_area["y0"] + region["y"] * area_h,
        "w": region["w"] * area_w,
        "h": region["h"] * area_h,
    }


def _render_slide_into(
    slide: Any,
    theme: dict[str, Any],
    layout: dict[str, Any],
    content: dict[str, Any],
    out_path: str,
    *,
    deck_style: dict[str, Any] | None = None,
) -> RenderResult:
    """Validate `content`, render every bound region into `slide`, and run QA."""
    _ensure_components_loaded()
    validate_against_schema(content, layout["content_schema"])

    header_override = (deck_style or {}).get("header_variant")
    if header_override in (None, "auto", "per_slide"):
        header_override = None

    painter = Painter(slide, theme)
    for region_name, region in layout["regions"].items():
        component_id = region.get("component")
        if not component_id:
            continue

        component = load_component(component_id)
        merged_params = {**component.get("params", {}), **(region.get("params") or {})}
        if component["render_fn"] == "section_header" and header_override:
            merged_params["variant"] = header_override
        component = {**component, "params": merged_params}

        render_fn = get_component_renderer(component["render_fn"])
        box = resolve_region_inches(region, theme["content_area"])
        content_key = region.get("content_key", region_name)
        slot_data = content.get(content_key, {})
        if component.get("slot_schema"):
            try:
                validate_against_schema(slot_data, component["slot_schema"])
            except Exception as exc:
                raise ValueError(
                    f"Invalid slot_data for region '{region_name}' ({component_id}): {exc}"
                ) from exc

        painter.current_region = region_name
        painter.current_component_id = component_id
        painter.current_render_fn = component["render_fn"]
        painter.record_region(region_name, component_id, component["render_fn"], box)
        comp_result = render_fn(
            painter=painter,
            box=box,
            theme=theme,
            component=component,
            slot_data=slot_data,
        )
        if isinstance(comp_result, dict):
            painter.warnings.extend(comp_result.get("warnings", []))

    qa_report = run_qa(
        painter.shape_boxes,
        sorted(painter.colors_used),
        theme,
        text_records=painter.text_records,
        region_records=painter.region_records,
        picture_regions=painter.picture_regions,
        placeholder_leaks=painter.placeholder_leaks,
    )
    return RenderResult(
        ok=qa_report.passed and not painter.text_overflows,
        warnings=painter.warnings,
        shapes_added=painter.shapes_added,
        out_path=out_path,
        qa_report=qa_report,
        text_overflows=painter.text_overflows,
        header_variant=painter.header_variant_used,
        toc_active_index=painter.toc_active_index,
        section_badge=painter.section_badge,
        is_section_divider=painter.is_section_divider,
    )


def render_page_from_spec(
    theme_id: str,
    layout_spec: dict[str, Any],
    content: dict[str, Any],
    out_path: str,
) -> RenderResult:
    """Render a single slide from an in-memory `layout_spec` dict (validated against layout schema)."""
    validate_against_schema(layout_spec, _load_json(SCHEMAS_DIR / "layout.schema.json"))
    theme = load_theme(theme_id)

    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError(
            "python-pptx is required to render slides. Install via `pip install -e .`."
        ) from exc

    prs = Presentation()
    prs.slide_width = Inches(theme["canvas"]["w_in"])
    prs.slide_height = Inches(theme["canvas"]["h_in"])
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    result = _render_slide_into(slide, theme, layout_spec, content, out_path)

    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    result.out_path = str(output)
    return result


def render_page(
    theme_id: str,
    layout_id: str,
    content: dict[str, Any],
    out_path: str,
) -> RenderResult:
    """Render a single PPTX slide from (theme_id, layout_id, content).

    The engine validates `content` against `layout.content_schema` before
    invoking component renderers. It never guesses or repairs invalid input.
    """
    theme = load_theme(theme_id)
    layout = load_layout(layout_id)

    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError(
            "python-pptx is required to render slides. Install via `pip install -e .`."
        ) from exc

    prs = Presentation()
    prs.slide_width = Inches(theme["canvas"]["w_in"])
    prs.slide_height = Inches(theme["canvas"]["h_in"])
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    result = _render_slide_into(slide, theme, layout, content, out_path)

    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    result.out_path = str(output)
    return result


def _resolve_deck_header_variant(
    theme: dict[str, Any],
    layouts: list[dict[str, Any]],
    deck_style: dict[str, Any] | None,
) -> str | None:
    """Choose one unified `section_header` variant for a multi-slide deck."""
    requested = (deck_style or {}).get("header_variant", "auto")
    if requested == "per_slide":
        return None
    if requested and requested != "auto":
        return str(requested)

    theme_default = (theme.get("defaults") or {}).get("header_variant")
    if theme_default:
        return str(theme_default)

    for layout in layouts:
        for region in layout.get("regions", {}).values():
            cid = region.get("component")
            if not cid:
                continue
            comp = load_component(cid)
            if comp.get("render_fn") == "section_header":
                merged = {**comp.get("params", {}), **(region.get("params") or {})}
                return str(merged.get("variant", "pill"))
    return None


def render_deck(
    theme_id: str,
    pages: list[dict[str, Any]],
    base_template: str | None,
    out_path: str,
    *,
    deck_style: dict[str, Any] | None = None,
) -> list[RenderResult]:
    """Render a multi-page PPTX deck by iterating over `{layout_id, content}` entries.

    By default (`deck_style=None` or `header_variant="auto"`), unifies the
    `C05_section_header` variant across all content slides so mixed layouts stay
    visually coherent. Pass `deck_style={"header_variant": "per_slide"}` to keep
    each layout's original header style.
    """
    theme = load_theme(theme_id)

    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError as exc:
        raise RuntimeError(
            "python-pptx is required to render decks. Install via `pip install -e .`."
        ) from exc

    prs = Presentation(base_template) if base_template else Presentation()
    if not base_template:
        prs.slide_width = Inches(theme["canvas"]["w_in"])
        prs.slide_height = Inches(theme["canvas"]["h_in"])

    resolved_layouts: list[dict[str, Any]] = []
    for page in pages:
        if "layout_spec" in page:
            layout = page["layout_spec"]
            validate_against_schema(layout, _load_json(SCHEMAS_DIR / "layout.schema.json"))
        elif "compose" in page:
            from .composer import compose_layout_spec

            layout = compose_layout_spec(**page["compose"])
        else:
            layout = load_layout(page["layout_id"])
        resolved_layouts.append(layout)

    unified_header = _resolve_deck_header_variant(theme, resolved_layouts, deck_style)
    effective_style = {**(deck_style or {})}
    if unified_header:
        effective_style["header_variant"] = unified_header

    blank_layout = prs.slide_layouts[6]
    results: list[RenderResult] = []

    for page, layout in zip(pages, resolved_layouts):
        slide = prs.slides.add_slide(blank_layout)
        results.append(
            _render_slide_into(
                slide,
                theme,
                layout,
                page["content"],
                out_path,
                deck_style=effective_style,
            )
        )

    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    return results
