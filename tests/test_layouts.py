"""Schema validation, registry consistency, tag composition, and layout QA tests."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from renderer.composer import (
    compose_deck,
    compose_layout_spec,
    compose_page,
    search_components,
    search_layouts,
    search_themes,
)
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
    slug_re = re.compile(r"^[a-z0-9-]+$")
    for folder, key, skip_underscore in (
        (THEMES_DIR, "themes", True),
        (COMPONENTS_DIR, "components", False),
        (LAYOUTS_DIR, "layouts", False),
    ):
        idx_entries = {x["id"]: x for x in _load_json(folder / "index.json")[key]}
        disk_files = {
            p.stem: _load_json(p)
            for p in _iter_data_files(folder)
            if not (skip_underscore and p.name.startswith("_"))
        }
        assert set(idx_entries) == set(disk_files)
        for item_id, doc in disk_files.items():
            entry = idx_entries[item_id]
            assert entry["name"] == doc["name"], f"name drift in {folder.name}/index.json for {item_id}"
            assert entry["tags"] == doc["tags"], f"tags drift in {folder.name}/index.json for {item_id}"
            for t in doc["tags"]:
                assert slug_re.fullmatch(t), f"Non-canonical tag {t!r} in {item_id}; use lowercase English slugs"


def test_tag_search_across_all_three_layers() -> None:
    # English canonical tags + Chinese alias backwards compatibility
    assert [t["id"] for t in search_themes(["red"])] == ["red-annual-report"]
    assert [t["id"] for t in search_themes(["红色"])] == ["red-annual-report"]

    # Every theme supports general "report" / "汇报" queries without domain lock-in
    report_themes = search_themes(["report"])
    assert {"blue-academic", "azure-horizon", "red-annual-report", "emerald-green"}.issubset(
        {t["id"] for t in report_themes}
    )

    blue_themes_en = search_themes(["blue", "report"], match_all=True)
    blue_themes_zh = search_themes(["蓝色", "汇报"], match_all=True)
    expected_blue = {
        "blue-academic",
        "azure-horizon",
        "navy-slate",
        "cobalt-tech",
        "steel-indigo",
        "sky-internet-blue",
    }
    assert expected_blue.issubset({t["id"] for t in blue_themes_en})
    assert expected_blue.issubset({t["id"] for t in blue_themes_zh})

    assert {"C17_gantt_timeline", "C30_gantt_bar_table"}.issubset({c["id"] for c in search_components(["gantt"])})
    assert {"C17_gantt_timeline", "C30_gantt_bar_table"}.issubset({c["id"] for c in search_components(["甘特图"])})

    assert {"L16_roadmap_matrix", "L19_figure_left_grid_right"}.issubset(
        {l["id"] for l in search_layouts(["matrix"])}
    )
    assert {"L16_roadmap_matrix", "L19_figure_left_grid_right"}.issubset(
        {l["id"] for l in search_layouts(["矩阵"])}
    )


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


def test_render_all_45_layouts_normal_length(tmp_path: Path) -> None:
    demos = [
        ("acad", _load_json(EXAMPLES_DIR / "demo_content.json")),
        ("ocean", _load_json(EXAMPLES_DIR / "demo_ocean_content.json")),
        ("p1", _load_json(EXAMPLES_DIR / "demo_p1_content.json")),
        ("p2", _load_json(EXAMPLES_DIR / "demo_p2_content.json")),
        ("p3", _load_json(EXAMPLES_DIR / "demo_p3_content.json")),
        ("p4", _load_json(EXAMPLES_DIR / "demo_p4_content.json")),
        ("pA", _load_json(EXAMPLES_DIR / "demo_pA_content.json")),
        ("pB", _load_json(EXAMPLES_DIR / "demo_pB_content.json")),
    ]

    covered_layouts = {p["layout_id"] for _, d in demos for p in d["pages"]}
    all_layouts = {p.stem for p in _iter_data_files(LAYOUTS_DIR)}
    assert covered_layouts == all_layouts

    for tag, demo in demos:
        theme_id = demo["theme_id"]
        pages = demo["pages"]
        for idx, page in enumerate(pages, 1):
            out_pptx = tmp_path / f"{tag}_{idx:02d}_{page['layout_id']}.pptx"
            res = render_page(theme_id, page["layout_id"], page["content"], str(out_pptx))
            assert out_pptx.exists()
            assert res.shapes_added > 0
            assert res.qa_report is not None and res.qa_report.passed, (
                f"{page['layout_id']} QA failed: {res.qa_report}"
            )
            assert not res.text_overflows, f"{page['layout_id']} overflowed: {res.text_overflows}"

        deck_path = tmp_path / f"{tag}_deck.pptx"
        deck_results = render_deck(theme_id, pages, None, str(deck_path))
        assert deck_path.exists()
        assert len(deck_results) == len(pages)


def _inflate_strings(obj: object, repeat: int = 2) -> object:
    if isinstance(obj, dict):
        return {k: (v if k in ("badge", "tag") else _inflate_strings(v, repeat)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_inflate_strings(v, repeat) for v in obj]
    if isinstance(obj, str) and not obj.startswith("theme."):
        return "测试极限文本扩展长度验证 " * repeat + obj
    return obj


def test_render_extreme_length_stress(tmp_path: Path) -> None:
    for demo_name in (
        "demo_content.json",
        "demo_ocean_content.json",
        "demo_p1_content.json",
        "demo_p2_content.json",
        "demo_p3_content.json",
        "demo_p4_content.json",
        "demo_pA_content.json",
        "demo_pB_content.json",
    ):
        demo = _load_json(EXAMPLES_DIR / demo_name)
        theme_id = demo["theme_id"]
        for idx, page in enumerate(demo["pages"], 1):
            extreme_content = copy.deepcopy(_inflate_strings(page["content"], repeat=2))
            out_pptx = tmp_path / f"extreme_{demo_name}_{idx:02d}.pptx"
            res = render_page(theme_id, page["layout_id"], extreme_content, str(out_pptx))
            assert res.qa_report is not None and res.qa_report.passed, (
                f"Extreme {page['layout_id']} failed QA: {res.qa_report}"
            )


def test_cross_theme_and_free_composition_remix(tmp_path: Path) -> None:
    """Prove themes, components, and layouts recombine freely into brand-new styles."""
    # 1. Cross-theme swap: PPT1 layout in Red Annual Report + PPT2 layout in Blue Academic
    demo1 = _load_json(EXAMPLES_DIR / "demo_content.json")
    demo2 = _load_json(EXAMPLES_DIR / "demo_ocean_content.json")
    r_red = render_page("red-annual-report", demo1["pages"][2]["layout_id"], demo1["pages"][2]["content"], str(tmp_path / "l03_red.pptx"))
    assert r_red.qa_report and r_red.qa_report.passed
    r_blue = render_page("blue-academic", demo2["pages"][5]["layout_id"], demo2["pages"][5]["content"], str(tmp_path / "l16_blue.pptx"))
    assert r_blue.qa_report and r_blue.qa_report.passed

    # 2. Brand-new synthesized layout combining C09_brace_tree (PPT1) + C18_progress_cards (PPT2) + C08_tag_conclusion_bar (PPT1)
    hybrid_spec = compose_layout_spec(
        layout_id="L98_hybrid_tree_progress",
        name="大括号分解+环形进度+结论底条（自由组合）",
        include_header=True,
        header_params={"variant": "open_numeral"},
        include_lead=True,
        lead_params={"banner_style": "solid"},
        include_conclusion=True,
        rows=[
            [
                {"key": "tree", "component": "C09_brace_tree", "weight": 0.62},
                {"key": "progress", "component": "C18_progress_cards", "weight": 0.38},
            ]
        ],
    )
    hybrid_content = {
        "header": {"badge": "5.1", "title": "自由组合示例：分解结构 + 进度里程碑"},
        "lead": {"points": ["按标签自由挑选构件并跨主题重组为全新页面样式"]},
        "tree": {
            "root": "总目标体系",
            "branches": ["子课题一", "子课题二", "子课题三"],
            "media": [{"label": "结构图占位 A"}, {"label": "结构图占位 B"}],
        },
        "progress": {
            "super_label": "阶段推进",
            "header": "关键指标完成度",
            "items": [
                {"media": {"label": "里程碑 1"}, "percent": 75},
                {"media": {"label": "里程碑 2"}, "percent": 45},
            ],
        },
        "conclusion": {"tag": "组合验证", "text": "同一套构件可在任意主题下自由拼装为全新版式"},
    }
    res_hybrid = compose_page("red-annual-report", hybrid_spec, hybrid_content, str(tmp_path / "hybrid_red.pptx"))
    assert res_hybrid.qa_report and res_hybrid.qa_report.passed
    assert not res_hybrid.text_overflows

    # 3. Non-academic Business/Product Quarterly Review using the exact same universal atoms
    biz_spec = compose_layout_spec(
        layout_id="L95_business_qbr_hybrid",
        name="业务季度复盘：对比表+甘特排期+行动清单",
        include_header=True,
        header_params={"variant": "pill"},
        include_lead=True,
        row_weights=[0.58, 0.42],
        rows=[
            [
                {"key": "kpi_table", "component": "C10_comparison_table", "weight": 0.45},
                {"key": "q_gantt", "component": "C17_gantt_timeline", "weight": 0.55},
            ],
            [
                {"key": "actions", "component": "C12_badge_rows", "weight": 1.0},
            ],
        ],
    )
    biz_content = {
        "header": {"badge": "Q4", "title": "华东区商业化运营复盘与下季度排期"},
        "lead": {"points": ["核心续费率提升至 {{92%}}，重点推进企业版交付自动化与渠道扩容"]},
        "kpi_table": {
            "headers": ["核心指标", "上季度", "本季度"],
            "rows": [
                ["新增签约客户", "128 家", "196 家"],
                ["客单价均值", "4.2 万元", "5.8 万元"],
                ["交付周期", "14 天", "6 天"],
            ],
        },
        "q_gantt": {
            "groups": [{"label": "Q1 交付冲刺", "start_col": 0, "end_col": 2}],
            "periods": [
                {"super": "2027", "label": "1月", "active": False},
                {"super": "2027", "label": "2月", "active": True},
                {"super": "2027", "label": "3月", "active": True},
            ],
            "tasks": [
                {"row": 0, "start_col": 0, "span_cols": 1.8, "date": "1月-2月", "title": "完成大客户标准包上线", "active": False},
                {"row": 1, "start_col": 1.0, "span_cols": 2.0, "date": "2月-3月", "title": "华南/西南渠道联合推广", "active": True},
            ],
        },
        "actions": {
            "rows": [
                {"badge": "获客增长", "description": "聚焦高净值行业标杆案例复制，提升线索转化效率。"},
                {"badge": "交付提效", "description": "上线自动化配置向导，将平均实施周期压降至 5 个工作日内。"},
            ]
        },
    }
    res_biz = compose_page("azure-horizon", biz_spec, biz_content, str(tmp_path / "biz_qbr.pptx"))
    assert res_biz.qa_report and res_biz.qa_report.passed
    assert not res_biz.text_overflows

    # 4. Cross-theme mix combining atoms from all 4 new PPTs (C20 + C24 + C26) across themes
    mix_all_spec = compose_layout_spec(
        layout_id="L94_cross_four_ppts_mix",
        name="全库跨域自由混搭：KPI网格+优劣势双栏",
        include_header=True,
        header_params={"variant": "full_bar"},
        rows=[
            [
                {"key": "kpis", "component": "C20_kpi_grid", "weight": 0.35},
                {"key": "swot", "component": "C24_pros_cons_split", "weight": 0.65},
            ]
        ],
    )
    mix_all_content = {
        "header": {"badge": "01", "title": "跨模板自由混搭：指标网格 + 优劣对照"},
        "kpis": {
            "header": "核心指标",
            "metrics": [
                {"value": "99.2%", "label": "稳定性", "highlight": True},
                {"value": "3.4x", "label": "吞吐提升", "highlight": False},
            ],
        },
        "swot": {
            "left_header": "优势",
            "right_header": "待优化",
            "left_items": ["架构高内聚、易扩展", "全自动边界与色值 QA"],
            "right_items": ["需补充更多行业图标", "持续扩充图谱模板"],
        },
    }
    for tid in ("emerald-green", "forest-pine", "navy-slate", "cobalt-tech", "red-annual-report", "steel-indigo", "sky-internet-blue"):
        r_mix = compose_page(tid, mix_all_spec, mix_all_content, str(tmp_path / f"mix_{tid}.pptx"))
        assert r_mix.qa_report and r_mix.qa_report.passed

    # 5. Cross-theme mix combining new logic chart (C32) + pros/cons split (C24) across batch2 & classic themes
    mix_logic_spec = compose_layout_spec(
        layout_id="L95_cross_logic_mix",
        name="跨域逻辑金字塔+优劣势混搭",
        include_header=True,
        header_params={"variant": "left_bar"},
        rows=[
            [
                {"key": "pyramid", "component": "C32_pyramid_layers", "weight": 0.56},
                {"key": "swot", "component": "C24_pros_cons_split", "weight": 0.44},
            ]
        ],
    )
    mix_logic_content = {
        "header": {"badge": "Cross-Theme Remix", "title": "五层架构金字塔与收益对照自由组合"},
        "pyramid": {
            "layers": [
                {"title": "战略顶层", "note": "统一顶层目标与评估准绳。"},
                {"title": "生态协作", "note": "开放标准接口连接多方节点。"},
                {"title": "场景应用", "note": "高频业务链路快速拼装交付。"},
                {"title": "通用中台", "note": "沉淀原子组件与质量校验器。"},
                {"title": "基础底座", "note": "稳定存储与结构化治理底座。"},
            ]
        },
        "swot": {
            "left_header": "核心收益",
            "right_header": "落地约束",
            "left_items": ["主题色一键切换", "布局比例自由编排"],
            "right_items": ["控制单页文案上限", "保持结构语义纯粹"],
        },
    }
    for tid in ("steel-indigo", "sky-internet-blue", "red-annual-report"):
        r_logic = compose_page(tid, mix_logic_spec, mix_logic_content, str(tmp_path / f"mix_logic_{tid}.pptx"))
        assert r_logic.qa_report and r_logic.qa_report.passed
        assert not r_logic.text_overflows


def test_skill_frontmatter_and_cli_workflow(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from renderer.__main__ import main as cli_main

    skill_md = (REPO_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert skill_md.startswith("---\n")
    fm_match = re.match(r"^---\n(.*?)\n---\n", skill_md, flags=re.DOTALL)
    assert fm_match is not None
    fm_body = fm_match.group(1)
    assert "name: ppt-atoms" in fm_body
    assert "description:" in fm_body

    assert cli_main(["search", "--kind", "components", "--tags", "金字塔"]) == 0
    search_out = json.loads(capsys.readouterr().out)
    assert search_out["count"] >= 1
    assert any(item["id"] == "C32_pyramid_layers" for item in search_out["items"])

    assert cli_main(["inspect", "--layout", "L40_pyramid_layers_page"]) == 0
    inspect_out = json.loads(capsys.readouterr().out)
    assert inspect_out["id"] == "L40_pyramid_layers_page"

    out_pptx = tmp_path / "cli_out.pptx"
    assert (
        cli_main(
            [
                "render",
                "--input",
                str(EXAMPLES_DIR / "demo_pB_content.json"),
                "--out",
                str(out_pptx),
                "--strict",
            ]
        )
        == 0
    )
    render_out = json.loads(capsys.readouterr().out)
    assert render_out["all_qa_passed"] is True
    assert render_out["strict_qa_passed"] is True
    assert render_out["slides"] == 6
    assert out_pptx.exists()

    # Catalog & --no-media filter + fallback search + inspect example_payload
    assert cli_main(["catalog", "--kind", "layouts", "--no-media"]) == 0
    cat_out = json.loads(capsys.readouterr().out)
    assert len(cat_out["layouts"]) >= 20
    assert all(not item["has_media_slot"] and item["required_keys"] for item in cat_out["layouts"])

    assert cli_main(["search", "--kind", "layouts", "--tags", "金字塔", "甘特图", "--all"]) == 0
    fb_out = json.loads(capsys.readouterr().out)
    assert fb_out["count"] == 0
    assert len(fb_out.get("fallback_or_matches", [])) >= 1

    assert cli_main(["inspect", "--component", "C20_kpi_grid"]) == 0
    comp_inspect = json.loads(capsys.readouterr().out)
    assert "example_payload" in comp_inspect and "metrics" in comp_inspect["example_payload"]

    # Declarative `compose` block inside pure deck.json via CLI `render --strict`
    comp_deck_json = tmp_path / "declarative_compose.json"
    comp_deck_json.write_text(
        json.dumps(
            {
                "theme_id": "cobalt-tech",
                "deck_style": {"header_variant": "full_bar"},
                "pages": [
                    {
                        "compose": {
                            "layout_id": "L99_decl_mix",
                            "include_header": True,
                            "include_conclusion": True,
                            "rows": [
                                [
                                    {"key": "kpis", "component": "C20_kpi_grid", "weight": 0.38},
                                    {"key": "swot", "component": "C24_pros_cons_split", "weight": 0.62},
                                ]
                            ],
                        },
                        "content": {
                            "header": {"badge": "01", "title": "纯 JSON 声明式自由组合验证"},
                            "kpis": {
                                "header": "关键指标",
                                "metrics": [
                                    {"value": "99.5%", "label": "稳定性", "highlight": True},
                                    {"value": "3.2x", "label": "效率提升", "highlight": False},
                                ],
                            },
                            "swot": {
                                "left_header": "优势能力",
                                "right_header": "待完善项",
                                "left_items": [
                                    {"title": "免代码拼装", "body": "纯 JSON 声明即可动态拼装新页面并通过完整校验。"},
                                    {"title": "跨主题复用", "body": "同一结构可在任意主题配色间无缝切换呈现。"},
                                ],
                                "right_items": [
                                    {"title": "持续扩充", "body": "随着模板沉淀持续丰富可组合原子构件类型。"},
                                    {"title": "密度把控", "body": "需保持各区域实质信息充实，避免空洞留白。"},
                                ],
                            },
                            "conclusion": {"tag": "结论", "text": "声明式自由组合让纯 JSON 与固定版式完全平权"},
                        },
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    comp_out = tmp_path / "declarative_compose.pptx"
    assert cli_main(["render", "-i", str(comp_deck_json), "-o", str(comp_out), "--strict"]) == 0
    decl_res = json.loads(capsys.readouterr().out)
    assert decl_res["strict_qa_passed"] is True and comp_out.exists()

    # pack-skill CLI generates lean root-SKILL.md zip without .git / thumbnails / MRDandPRD.md
    import zipfile

    zip_out = tmp_path / "ppt-atoms-skill.zip"
    assert cli_main(["pack-skill", "-o", str(zip_out), "--format", "flat", "--include-examples"]) == 0
    pack_res = json.loads(capsys.readouterr().out)
    assert pack_res["files_packed"] >= 100 and pack_res["size_kb"] < 500
    with zipfile.ZipFile(zip_out, "r") as zf:
        names = set(zf.namelist())
        assert "SKILL.md" in names
        assert "MRDandPRD.md" not in names
        assert not any("thumbnails/" in n or ".git/" in n for n in names)

    # extract-media CLI extracts DOCX embedded images with surrounding heading & caption context
    from PIL import Image

    sample_png = tmp_path / "sample_arch.png"
    Image.new("RGB", (320, 180), (40, 100, 200)).save(sample_png)
    sample_docx = tmp_path / "demo_doc.docx"
    with zipfile.ZipFile(sample_docx, "w") as dz:
        dz.write(sample_png, "word/media/image1.png")
        dz.writestr(
            "word/_rels/document.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>'
            "</Relationships>",
        )
        dz.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            "<w:body>"
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>1. 系统架构总览</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>下图展示核心执行链路。</w:t></w:r></w:p>'
            '<w:p><w:r><w:drawing><a:blip r:embed="rId1"/></w:drawing></w:r></w:p>'
            '<w:p><w:r><w:t>图 1 核心架构运行结果</w:t></w:r></w:p>'
            "</w:body></w:document>",
        )

    media_out = tmp_path / "extracted_media"
    assert cli_main(["extract-media", "-i", str(sample_docx), "-o", str(media_out)]) == 0
    ext_res = json.loads(capsys.readouterr().out)
    assert ext_res["count"] == 1
    asset = ext_res["assets"][0]
    assert asset["section_heading"] == "1. 系统架构总览"
    assert "图 1" in asset["caption"]
    assert asset["orientation"] == "landscape"
    assert Path(asset["path"]).exists()

    # PDF media extraction: bilingual caption dedup + strict column isolation
    import fitz

    sample_pdf = tmp_path / "demo_paper.pdf"
    pdoc = fitz.open()
    page = pdoc.new_page(width=595, height=842)
    # Left column prose + vector diagram + bilingual stacked caption (Fig. 1 + 图１)
    page.insert_text((48, 80), "This paragraph sits above the left figure and ends properly.", fontsize=10)
    page.draw_rect(fitz.Rect(65, 110, 240, 220), color=(0.1, 0.3, 0.7), fill=(0.9, 0.94, 1.0), width=1.5)
    page.insert_text((110, 170), "Encoder", fontsize=11)
    page.insert_text((95, 240), "Fig. 1 Left architecture", fontsize=9)
    # Right column unrelated prose should NOT contaminate left-column crop
    page.insert_text((320, 140), "Right column prose must remain isolated from left figure.", fontsize=10)
    pdoc.save(str(sample_pdf))
    pdoc.close()

    pdf_media_out = tmp_path / "extracted_pdf_media"
    assert cli_main(["extract-media", "-i", str(sample_pdf), "-o", str(pdf_media_out)]) == 0
    pdf_res = json.loads(capsys.readouterr().out)
    assert pdf_res["count"] == 1
    pdf_asset = pdf_res["assets"][0]
    assert pdf_asset["source_type"] == "pdf_figure"
    assert "Fig. 1" in pdf_asset["caption"]
    assert pdf_asset["width_px"] < 900  # strictly confined to left column, not full page


def test_uniform_sibling_fonts_and_deck_unification(tmp_path: Path) -> None:
    from pptx import Presentation
    from renderer.qa import run_deck_qa

    # 1. TOC with mixed short & long chapter titles must render ALL items at the exact same font size
    toc_out = tmp_path / "toc_uniform.pptx"
    toc_res = render_page(
        "red-annual-report",
        "L02_toc_sidebar",
        {
            "sidebar": {"title": "汇报目录", "subtitle_en": "CONTENTS"},
            "toc": {
                "active_index": 0,
                "items": [
                    "一、学习情况总结",
                    "二、试用期核心工作完成情况：多平台全矩阵验证与工具沉淀复盘",
                    "三、考核指标达成",
                    "四、不足与改进方案",
                    "五、后续重点规划",
                ],
            },
        },
        str(toc_out),
    )
    assert toc_res.qa_report and toc_res.qa_report.passed
    assert not toc_res.qa_report.font_issues
    prs = Presentation(str(toc_out))
    item_pts = [
        shp.text_frame.paragraphs[0].runs[0].font.size.pt
        for shp in prs.slides[0].shapes
        if shp.has_text_frame and shp.text_frame.text.startswith(("一、", "二、", "三、", "四、", "五、"))
    ]
    assert len(item_pts) == 5 and len(set(item_pts)) == 1 and item_pts[0] >= 12.0

    # 1b. Overview TOC mode (active_index=-1) renders all chapters equally without dimming 2..N
    toc_all_out = tmp_path / "toc_overview.pptx"
    toc_all_res = render_page(
        "red-annual-report",
        "L02_toc_sidebar",
        {
            "sidebar": {"title": "汇报目录", "subtitle_en": "CONTENTS"},
            "toc": {
                "active_index": -1,
                "items": ["一、背景与目标", "二、核心方案", "三、实测结果", "四、后续规划"],
            },
        },
        str(toc_all_out),
    )
    assert toc_all_res.qa_report and toc_all_res.qa_report.passed and toc_all_res.qa_report.strict_passed
    prs_ov = Presentation(str(toc_all_out))
    item_colors = {
        str(shp.text_frame.paragraphs[0].runs[0].font.color.rgb)
        for shp in prs_ov.slides[0].shapes
        if shp.has_text_frame and shp.text_frame.text.startswith(("一、", "二、", "三、", "四、"))
    }
    assert len(item_colors) == 1

    # 2. Mixing layouts with different default header variants auto-unifies across any theme
    p3 = _load_json(EXAMPLES_DIR / "demo_p3_content.json")["pages"]
    pB = _load_json(EXAMPLES_DIR / "demo_pB_content.json")["pages"]
    mixed_pages = [p3[0], p3[1], pB[3]]  # full_bar + open_numeral + left_bar
    for tid in ("red-annual-report", "emerald-green", "sky-internet-blue"):
        res_auto = compose_deck(tid, mixed_pages, str(tmp_path / f"unified_{tid}.pptx"))
        dqa = run_deck_qa(res_auto)
        assert dqa.passed
        assert dqa.header_inconsistency is None
        assert len(dqa.header_variants_used) == 1

    # Explicit per_slide mode preserves individual headers and deck_qa flags inconsistency
    res_per = compose_deck(
        "red-annual-report",
        mixed_pages,
        str(tmp_path / "per_slide.pptx"),
        deck_style={"header_variant": "per_slide"},
    )
    dqa_per = run_deck_qa(res_per)
    assert len(dqa_per.header_variants_used) >= 2
    assert dqa_per.header_inconsistency is not None

    # 3. Navigation pairing QA: active_index=0 across multi-chapter deck without later dividers warns;
    #    setting active_index=-1 or inserting active_index=1 clears the warning.
    c1 = {
        "layout_id": "L40_pyramid_layers_page",
        "content": {
            "header": {"badge": "01", "title": "第一章结构模型"},
            "pyramid": {"layers": [{"title": "顶层", "note": "策略牵引说明。"}, {"title": "中层", "note": "能力中台说明。"}, {"title": "底层", "note": "数据基座说明。"}]},
        },
    }
    c2 = {
        "layout_id": "L40_pyramid_layers_page",
        "content": {
            "header": {"badge": "02", "title": "第二章演进路径"},
            "pyramid": {"layers": [{"title": "阶段三", "note": "全面推广落地。"}, {"title": "阶段二", "note": "工具链闭环。"}, {"title": "阶段一", "note": "试点验证基线。"}]},
        },
    }
    toc_base = {"sidebar": {"title": "汇报目录", "subtitle_en": "CONTENTS"}, "toc": {"items": ["一、体系架构", "二、演进路径", "三、落地成效"]}}
    toc_ch1 = {"layout_id": "L02_toc_sidebar", "content": {**toc_base, "toc": {**toc_base["toc"], "active_index": 0}}}
    toc_ch2 = {"layout_id": "L02_toc_sidebar", "content": {**toc_base, "toc": {**toc_base["toc"], "active_index": 1}}}
    toc_ov = {"layout_id": "L02_toc_sidebar", "content": {**toc_base, "toc": {**toc_base["toc"], "active_index": -1}}}

    dqa_missing = run_deck_qa(compose_deck("red-annual-report", [toc_ch1, c1, c2], str(tmp_path / "nav_miss.pptx")))
    assert dqa_missing.navigation_warnings

    dqa_paired = run_deck_qa(compose_deck("red-annual-report", [toc_ch1, c1, toc_ch2, c2], str(tmp_path / "nav_pair.pptx")))
    assert not dqa_paired.navigation_warnings

    dqa_ov = run_deck_qa(compose_deck("red-annual-report", [toc_ov, c1, c2], str(tmp_path / "nav_ov.pptx")))
    assert not dqa_ov.navigation_warnings


def test_hollow_box_imbalance_and_proportion_guardrails(tmp_path: Path) -> None:
    # 1. Extreme column imbalance rejected by compose_layout_spec
    with pytest.raises(ValueError):
        compose_layout_spec(
            layout_id="L90_bad_ratio",
            rows=[
                [
                    {"key": "a", "component": "C07_panel_card", "weight": 0.10},
                    {"key": "b", "component": "C07_panel_card", "weight": 0.90},
                ]
            ],
        )

    # 2. Large half-page card with 1 short line triggers severe_hollow_regions & imbalanced_siblings
    spec = compose_layout_spec(
        layout_id="L91_hollow_probe",
        include_header=True,
        rows=[
            [
                {"key": "left", "component": "C07_panel_card", "weight": 0.5, "params": {"header_style": "solid"}},
                {"key": "right", "component": "C07_panel_card", "weight": 0.5, "params": {"header_style": "solid"}},
            ]
        ],
    )
    res = compose_page(
        "blue-academic",
        spec,
        {
            "header": {"badge": "01", "title": "大框空洞与失衡自检验证"},
            "left": {"header": "极空卡片", "points": ["只有一句话"]},
            "right": {
                "header": "高密度卡片",
                "points": [
                    "第一条详实技术机制与关键性能数据验证说明，涵盖多平台对照结果与稳定性评估。",
                    "第二条完整工具链建设、自动化回归脚本沉淀与跨节点并发执行效率提升 3.2 倍。",
                    "第三条针对边界异常、内存泄漏与依赖缺失的根因定位方法论与最小复现用例闭环。",
                    "第四条阶段性交付物清单、里程碑节点达成情况以及下阶段演进路径与风控策略。",
                    "第五条量化收益汇总：人工排查耗时下降 65%，核心指标达成率达到 120%。",
                ],
            },
        },
        str(tmp_path / "hollow.pptx"),
    )
    assert res.qa_report is not None
    assert res.qa_report.passed  # geometric bounds/overlaps still clean
    assert res.qa_report.severe_hollow_regions  # caught severe hollow box!
    assert res.qa_report.imbalanced_siblings  # caught sibling imbalance!
    assert res.qa_report.strict_passed is False

    # 3. 5-node concentric_rings must have zero spoke-node QA overlaps
    r5 = render_page(
        "sky-internet-blue",
        "L41_concentric_rings_page",
        {
            "header": {"badge": "Five-Node Ring", "title": "五节点同心圆辐射架构验证"},
            "rings": {
                "core": "核心底座",
                "mid_ring": "统一契约层",
                "nodes": [
                    {"title": "节点一", "desc": "输入解析"},
                    {"title": "节点二", "desc": "逻辑变换"},
                    {"title": "节点三", "desc": "渲染输出"},
                    {"title": "节点四", "desc": "交互入口"},
                    {"title": "节点五", "desc": "审计监控"},
                ],
            },
        },
        str(tmp_path / "rings_5.pptx"),
    )
    assert r5.qa_report and r5.qa_report.passed and r5.qa_report.strict_passed

    # 4. C30_gantt_bar_table honors custom domain-neutral column headers
    from pptx import Presentation

    g_out = tmp_path / "gantt_custom_hdr.pptx"
    rg = render_page(
        "forest-pine",
        "L38_gantt_bar_table",
        {
            "header": {"badge": "03", "title": "自定义排期表头验证"},
            "schedule": {
                "index_header": "编号",
                "content_header": "核心交付事项",
                "owner_header": "里程碑目标",
                "periods": ["Q1", "Q2", "Q3"],
                "rows": [
                    {"content": "完成框架设计与首轮基线验证", "tag": "方案落地", "start": 0.0, "span": 1.2},
                    {"content": "推进全量优化与自动化回归验收", "tag": "正式验收", "start": 1.0, "span": 2.0, "highlight": True},
                ],
            },
        },
        str(g_out),
    )
    assert rg.qa_report and rg.qa_report.passed and rg.qa_report.strict_passed
    g_texts = {s.text_frame.text.strip() for s in Presentation(str(g_out)).slides[0].shapes if s.has_text_frame}
    assert {"编号", "核心交付事项", "里程碑目标"}.issubset(g_texts)

    # 5. Component-level slot_schema catches invalid inner payloads cleanly before rendering
    bad_kpi_spec = compose_layout_spec(
        layout_id="L92_bad_kpi_slot",
        rows=[[{"key": "kpis", "component": "C20_kpi_grid", "weight": 1.0}]],
    )
    with pytest.raises(ValueError, match="Invalid slot_data for region 'kpis'"):
        compose_page(
            "cobalt-tech",
            bad_kpi_spec,
            {
                "header": {"badge": "01", "title": "非法槽位拦截测试"},
                "kpis": {"metrics": ["99%"]},  # must be [{value, label}], not list[str]
            },
            str(tmp_path / "bad_kpi.pptx"),
        )

    # 6. Painter.picture(fit="contain") preserves wide diagram aspect ratio with zero cropping
    from PIL import Image
    from pptx import Presentation

    wide_png = tmp_path / "wide_chart.png"
    Image.new("RGB", (1200, 400), (30, 80, 160)).save(wide_png)
    pic_spec = compose_layout_spec(
        layout_id="L93_picture_contain_check",
        rows=[[{"key": "card", "component": "C07_panel_card", "weight": 1.0}]],
    )
    pic_out = tmp_path / "pic_contain.pptx"
    r_pic = compose_page(
        "sky-internet-blue",
        pic_spec,
        {
            "header": {"badge": "01", "title": "图片等比缩放不裁切验证"},
            "card": {"header": "架构图表", "media": [{"path": str(wide_png), "caption": "3:1 宽幅架构图"}]},
        },
        str(pic_out),
    )
    assert r_pic.qa_report and r_pic.qa_report.passed
    pics = [s for s in Presentation(str(pic_out)).slides[0].shapes if s.shape_type == 13]
    assert len(pics) == 1
    assert pics[0].width / pics[0].height == pytest.approx(3.0, rel=0.05)
    assert pics[0].crop_left == 0 and pics[0].crop_top == 0


def test_extract_media_pptx_and_xlsx_charts(tmp_path: Path) -> None:
    """Verify PPTX (embedded images + repeated-watermark filtering + native charts) and XLSX charts/images."""
    from PIL import Image
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches
    import openpyxl
    from openpyxl.chart import BarChart, PieChart, Reference
    from openpyxl.drawing.image import Image as XLImage

    from renderer.media_extractor import extract_media_from_path

    # 1. Build synthetic PPTX: 4 slides with repeated logo watermark + 1 real figure + 1 native column chart
    logo_png = tmp_path / "corp_logo.png"
    Image.new("RGB", (160, 100), (180, 30, 30)).save(logo_png)
    fig_png = tmp_path / "arch_screenshot.png"
    Image.new("RGB", (420, 240), (30, 110, 200)).save(fig_png)

    prs = Presentation()
    blank = prs.slide_layouts[5]
    for i in range(4):
        sl = prs.slides.add_slide(blank)
        if sl.shapes.title:
            sl.shapes.title.text = f"第 {i + 1} 页：示例主题"
        sl.shapes.add_picture(str(logo_png), Inches(0.2), Inches(0.2), Inches(0.8), Inches(0.5))
        if i == 1:
            sl.shapes.add_picture(str(fig_png), Inches(1.0), Inches(1.8), Inches(4.5), Inches(2.6))
        if i == 2:
            cdata = CategoryChartData()
            cdata.categories = ["7月", "8月", "9月"]
            cdata.add_series("闭环数", (4, 6, 12))
            cdata.add_series("新增数", (5, 7, 9))
            ch_shape = sl.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1.0), Inches(1.6), Inches(6.0), Inches(3.8), cdata
            )
            ch_shape.chart.has_title = True
            ch_shape.chart.chart_title.text_frame.text = "月度闭环趋势"
    pptx_file = tmp_path / "sample_deck.pptx"
    prs.save(str(pptx_file))

    pptx_out = tmp_path / "pptx_media"
    pptx_mf = extract_media_from_path(pptx_file, pptx_out)
    types = [a["source_type"] for a in pptx_mf["assets"]]
    # Repeated logo on 4/4 slides must be filtered out; only real slide-2 image + slide-3 chart remain
    assert types.count("pptx_image") == 1
    assert types.count("pptx_chart") == 1
    img_asset = next(a for a in pptx_mf["assets"] if a["source_type"] == "pptx_image")
    ch_asset = next(a for a in pptx_mf["assets"] if a["source_type"] == "pptx_chart")
    assert img_asset["page"] == 2 and "第 2 页" in img_asset["section_heading"]
    assert ch_asset["page"] == 3 and "月度闭环趋势" in ch_asset["caption"]
    assert ch_asset["chart_data"]["categories"] == ["7月", "8月", "9月"]
    assert ch_asset["chart_data"]["series"][0]["values"] == [4.0, 6.0, 12.0]
    assert Path(ch_asset["path"]).exists()

    # 2. Build synthetic XLSX: data table + embedded image + uncached openpyxl BarChart & PieChart
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "性能统计"
    ws.append(["阶段", "优化前", "优化后"])
    ws.append(["Q1", 120, 45])
    ws.append(["Q2", 140, 38])
    ws.append(["Q3", 135, 29])

    xl_img_png = tmp_path / "bench_capture.png"
    Image.new("RGB", (320, 200), (20, 140, 90)).save(xl_img_png)
    ws.add_image(XLImage(str(xl_img_png)), "F2")

    bar = BarChart()
    bar.title = "季度耗时优化对比"
    bar.add_data(Reference(ws, min_col=2, max_col=3, min_row=1, max_row=4), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=1, min_row=2, max_row=4))
    ws.add_chart(bar, "A8")

    pie = PieChart()
    pie.title = "优化后占比分布"
    pie.add_data(Reference(ws, min_col=3, min_row=1, max_row=4), titles_from_data=True)
    pie.set_categories(Reference(ws, min_col=1, min_row=2, max_row=4))
    ws.add_chart(pie, "F16")

    xlsx_file = tmp_path / "sample_metrics.xlsx"
    wb.save(str(xlsx_file))

    xlsx_out = tmp_path / "xlsx_media"
    xlsx_mf = extract_media_from_path(xlsx_file, xlsx_out)
    xtypes = [a["source_type"] for a in xlsx_mf["assets"]]
    assert xtypes.count("xlsx_image") == 1
    assert xtypes.count("xlsx_chart") == 2
    xcharts = [a for a in xlsx_mf["assets"] if a["source_type"] == "xlsx_chart"]
    assert all(Path(c["path"]).exists() for c in xcharts)
    bar_asset = next(c for c in xcharts if c["chart_data"]["chart_type"] == "column")
    pie_asset = next(c for c in xcharts if c["chart_data"]["chart_type"] == "pie")
    assert bar_asset["section_heading"] == "性能统计"
    assert bar_asset["chart_data"]["categories"] == ["Q1", "Q2", "Q3"]
    assert bar_asset["chart_data"]["series"][0]["values"] == [120.0, 140.0, 135.0]
    assert pie_asset["chart_data"]["series"][0]["values"] == [45.0, 38.0, 29.0]
