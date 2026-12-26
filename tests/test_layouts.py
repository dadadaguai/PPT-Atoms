"""Schema validation, registry consistency, and layout QA tests (PRD 2.7)."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from renderer.engine import render_deck, render_page, resolve_region_inches, resolve_theme_ref
from renderer.qa import BBox, run_qa
from renderer.text_budget import apply_text_budget

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
THEMES_DIR = REPO_ROOT / "themes"
COMPONENTS_DIR = REPO_ROOT / "components"
LAYOUTS_DIR = REPO_ROOT / "layouts"
EXAMPLES_DIR = REPO_ROOT / "examples"

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{3,8}$")


def _load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _iter_data_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.json") if p.name != "index.json")


def _find_hex_strings(obj: object, prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            hits.extend(_find_hex_strings(v, f"{prefix}.{k}" if prefix else k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(_find_hex_strings(v, f"{prefix}[{i}]"))
    elif isinstance(obj, str) and _HEX_COLOR_RE.match(obj.strip()):
        hits.append(f"{prefix}={obj}")
    return hits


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


def test_components_conform_to_schema_and_no_hex_colors() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = _load_json(SCHEMAS_DIR / "component.schema.json")
    for comp_path in _iter_data_files(COMPONENTS_DIR):
        data = _load_json(comp_path)
        jsonschema.validate(instance=data, schema=schema)
        assert not _find_hex_strings(data), f"Hex color leaked into {comp_path.name}"


def test_layouts_conform_to_schema_and_no_hex_colors() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = _load_json(SCHEMAS_DIR / "layout.schema.json")
    comp_ids = {p.stem for p in _iter_data_files(COMPONENTS_DIR)}
    for layout_path in _iter_data_files(LAYOUTS_DIR):
        data = _load_json(layout_path)
        jsonschema.validate(instance=data, schema=schema)
        assert not _find_hex_strings(data), f"Hex color leaked into {layout_path.name}"
        for cid in data["components_used"]:
            assert cid in comp_ids, f"{layout_path.name} references missing component {cid}"


def test_index_registries_in_sync() -> None:
    themes_idx = {t["id"] for t in _load_json(THEMES_DIR / "index.json")["themes"]}
    theme_files = {p.stem for p in _iter_data_files(THEMES_DIR) if not p.name.startswith("_")}
    assert themes_idx == theme_files

    comps_idx = {c["id"] for c in _load_json(COMPONENTS_DIR / "index.json")["components"]}
    comp_files = {p.stem for p in _iter_data_files(COMPONENTS_DIR)}
    assert comps_idx == comp_files

    layouts_idx = {l["id"] for l in _load_json(LAYOUTS_DIR / "index.json")["layouts"]}
    layout_files = {p.stem for p in _iter_data_files(LAYOUTS_DIR)}
    assert layouts_idx == layout_files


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


def test_render_all_layouts_normal_length(tmp_path: Path) -> None:
    demo = _load_json(EXAMPLES_DIR / "demo_content.json")
    theme_id = demo["theme_id"]
    pages = demo["pages"]

    covered_layouts = {p["layout_id"] for p in pages}
    all_layouts = {p.stem for p in _iter_data_files(LAYOUTS_DIR)}
    assert covered_layouts == all_layouts

    for idx, page in enumerate(pages, 1):
        out_pptx = tmp_path / f"page_{idx:02d}_{page['layout_id']}.pptx"
        res = render_page(theme_id, page["layout_id"], page["content"], str(out_pptx))
        assert out_pptx.exists()
        assert res.shapes_added > 0
        assert res.qa_report is not None
        assert res.qa_report.passed, (
            f"{page['layout_id']} QA failed: oob={res.qa_report.out_of_bounds}, "
            f"overlaps={res.qa_report.overlaps}, colors={res.qa_report.non_theme_colors}"
        )
        assert not res.text_overflows, f"{page['layout_id']} overflowed: {res.text_overflows}"

    deck_path = tmp_path / "demo_deck.pptx"
    deck_results = render_deck(theme_id, pages, None, str(deck_path))
    assert deck_path.exists()
    assert len(deck_results) == len(pages)
    assert all(r.ok for r in deck_results)


def _inflate_strings(obj: object, repeat: int = 2) -> object:
    if isinstance(obj, dict):
        return {k: (v if k in ("badge", "tag") else _inflate_strings(v, repeat)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_inflate_strings(v, repeat) for v in obj]
    if isinstance(obj, str) and not obj.startswith("theme."):
        return "测试极限文本扩展长度验证 " * repeat + obj
    return obj


def test_render_extreme_length_stress(tmp_path: Path) -> None:
    demo = _load_json(EXAMPLES_DIR / "demo_content.json")
    theme_id = demo["theme_id"]
    for idx, page in enumerate(demo["pages"], 1):
        extreme_content = copy.deepcopy(_inflate_strings(page["content"], repeat=2))
        out_pptx = tmp_path / f"extreme_{idx:02d}.pptx"
        res = render_page(theme_id, page["layout_id"], extreme_content, str(out_pptx))
        assert res.qa_report is not None
        assert res.qa_report.passed, (
            f"Extreme {page['layout_id']} broke bounds/overlaps/colors: {res.qa_report}"
        )
