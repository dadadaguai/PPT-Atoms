"""Schema validation and layout QA tests (PRD 2.7).

Validates:
1. All schema files in `schemas/` are valid JSON Schemas.
2. All JSON definitions in `themes/`, `components/`, and `layouts/` conform to their schemas.
3. Core renderer utilities (`text_budget`, `qa`, `resolve_region_inches`, `resolve_theme_ref`) work as expected.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from renderer.engine import resolve_region_inches, resolve_theme_ref
from renderer.qa import BBox, run_qa
from renderer.text_budget import apply_text_budget

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
THEMES_DIR = REPO_ROOT / "themes"
COMPONENTS_DIR = REPO_ROOT / "components"
LAYOUTS_DIR = REPO_ROOT / "layouts"


def _load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _iter_data_files(directory: Path) -> list[Path]:
    return sorted(
        p for p in directory.glob("*.json") if p.name != "index.json"
    )


def test_schemas_are_valid_json_schema() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    for schema_path in sorted(SCHEMAS_DIR.glob("*.schema.json")):
        schema = _load_json(schema_path)
        jsonschema.Draft7Validator.check_schema(schema)


def test_themes_conform_to_schema() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = _load_json(SCHEMAS_DIR / "theme.schema.json")
    for theme_path in _iter_data_files(THEMES_DIR):
        jsonschema.validate(instance=_load_json(theme_path), schema=schema)


def test_components_conform_to_schema() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = _load_json(SCHEMAS_DIR / "component.schema.json")
    for comp_path in _iter_data_files(COMPONENTS_DIR):
        jsonschema.validate(instance=_load_json(comp_path), schema=schema)


def test_layouts_conform_to_schema() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = _load_json(SCHEMAS_DIR / "layout.schema.json")
    for layout_path in _iter_data_files(LAYOUTS_DIR):
        jsonschema.validate(instance=_load_json(layout_path), schema=schema)


def test_text_budget_strategies() -> None:
    budget_shrink = {
        "max_chars": 10,
        "chars_per_line": 5,
        "overflow_strategy": "shrink_font",
    }
    res = apply_text_budget("一二三四五六七八九十超长", budget_shrink, base_font_size_pt=14.0)
    assert res.overflowed is True
    assert res.font_size_pt < 14.0
    assert res.warnings

    budget_trunc = {
        "max_chars": 6,
        "chars_per_line": 6,
        "overflow_strategy": "truncate_ellipsis",
    }
    res_trunc = apply_text_budget("一二三四五六七八", budget_trunc, base_font_size_pt=12.0)
    assert res_trunc.overflowed is True
    assert res_trunc.text.endswith("…")
    assert len(res_trunc.text) == 6


def test_qa_and_geometry_helpers() -> None:
    theme = _load_json(THEMES_DIR / "_template.json")
    assert resolve_theme_ref("theme.colors.main", theme) == theme["colors"]["main"]

    box_in = resolve_region_inches(
        {"x": 0.0, "y": 0.0, "w": 0.5, "h": 1.0}, theme["content_area"]
    )
    assert box_in["x"] == pytest.approx(theme["content_area"]["x0"])
    assert box_in["w"] == pytest.approx(
        (theme["content_area"]["x1"] - theme["content_area"]["x0"]) * 0.5
    )

    report = run_qa(
        boxes=[
            BBox("card_1", 1.0, 1.5, 3.0, 2.0),
            BBox("card_2", 4.5, 1.5, 3.0, 2.0),
        ],
        rendered_hex_colors=[theme["colors"]["main"], theme["colors"]["white"]],
        theme=theme,
    )
    assert report.passed is True
