"""Core PPT-Atoms rendering engine.

Fixed public interface (PRD 2.5):
- render_page(theme_id, layout_id, content, out_path) -> RenderResult
- render_deck(theme_id, pages, base_template, out_path) -> list[RenderResult]
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .components import get_component_renderer

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
THEMES_DIR = REPO_ROOT / "themes"
COMPONENTS_DIR = REPO_ROOT / "components"
LAYOUTS_DIR = REPO_ROOT / "layouts"


@dataclass
class RenderResult:
    """Structured result returned by render_page."""

    ok: bool
    warnings: list[str] = field(default_factory=list)
    shapes_added: int = 0
    out_path: str | None = None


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


def resolve_theme_ref(value: Any, theme: dict[str, Any]) -> Any:
    """Resolve `theme.xxx.yyy` references against the loaded theme object."""
    if not isinstance(value, str) or not value.startswith("theme."):
        return value

    current: Any = theme
    for part in value.split(".")[1:]:
        if not isinstance(current, dict) or part not in current:
            raise KeyError(f"Unresolved theme variable reference: {value}")
        current = current[part]
    return current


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

    validate_against_schema(content, layout["content_schema"])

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
    blank_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank_layout)

    warnings: list[str] = []
    shapes_added = 0

    for region_name, region in layout["regions"].items():
        component_id = region.get("component")
        if not component_id:
            continue

        component = load_component(component_id)
        render_fn = get_component_renderer(component["render_fn"])
        box = resolve_region_inches(region, theme["content_area"])
        content_key = region.get("content_key", region_name)
        slot_data = content.get(content_key, {})

        comp_result = render_fn(
            slide=slide,
            box=box,
            theme=theme,
            component=component,
            slot_data=slot_data,
        )
        shapes_added += comp_result.get("shapes_added", 0)
        warnings.extend(comp_result.get("warnings", []))

    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))

    return RenderResult(
        ok=True,
        warnings=warnings,
        shapes_added=shapes_added,
        out_path=str(output),
    )


def render_deck(
    theme_id: str,
    pages: list[dict[str, Any]],
    base_template: str | None,
    out_path: str,
) -> list[RenderResult]:
    """Render a multi-page PPTX deck by iterating over `{layout_id, content}` entries."""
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

    blank_layout = prs.slide_layouts[6]
    results: list[RenderResult] = []

    for page in pages:
        layout = load_layout(page["layout_id"])
        content = page["content"]
        validate_against_schema(content, layout["content_schema"])

        slide = prs.slides.add_slide(blank_layout)
        warnings: list[str] = []
        shapes_added = 0

        for region_name, region in layout["regions"].items():
            component_id = region.get("component")
            if not component_id:
                continue

            component = load_component(component_id)
            render_fn = get_component_renderer(component["render_fn"])
            box = resolve_region_inches(region, theme["content_area"])
            content_key = region.get("content_key", region_name)
            slot_data = content.get(content_key, {})

            comp_result = render_fn(
                slide=slide,
                box=box,
                theme=theme,
                component=component,
                slot_data=slot_data,
            )
            shapes_added += comp_result.get("shapes_added", 0)
            warnings.extend(comp_result.get("warnings", []))

        results.append(
            RenderResult(
                ok=True,
                warnings=warnings,
                shapes_added=shapes_added,
                out_path=out_path,
            )
        )

    output = Path(out_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    return results
