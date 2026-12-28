---
name: ppt-atoms
description: >-
  Design, compose, and render domain-agnostic, high-information-density
  PowerPoint (.pptx) decks using the PPT-Atoms 3-layer design system (themes,
  components, layouts, and dynamic cross-template composer) with automated
  geometry, text-overflow, and theme-color QA. Use when the user asks to
  create, structure, design, or generate PPT/PPTX slides, pitch decks, reports,
  roadmaps, or analytical diagrams, or when distilling new PPT styles into
  reusable atoms.
---

# PPT-Atoms — Universal Agent Skill & Rendering Guide

This directory is a self-contained **PPT-Atoms Skill** (compatible with Antigravity, Claude Code, Codex, Cursor, Trae, CodeBuddy, Qoder, OpenCode, Pi, Gemini CLI, and any Agent Skills–compatible runtime).

Let `SKILL_DIR` be the directory containing this `SKILL.md` file.

---

## 0. Setup & Invocation from Any Workspace

`renderer/` automatically resolves `themes/`, `components/`, `layouts/`, and `schemas/` relative to `SKILL_DIR`, so you can run it from **any user project directory** (`cwd`) and write `.pptx` outputs directly into the user's workspace.

1. **Check Python runtime & dependencies** (Python 3.10+):
   ```bash
   python -c "import pptx, jsonschema, PIL"
   ```
   If any dependency is missing, install editable from `SKILL_DIR`:
   ```bash
   pip install -e "<SKILL_DIR>"
   ```
   *(After `pip install -e`, the `ppt-atoms` CLI command is available globally; otherwise invoke with `PYTHONPATH="<SKILL_DIR>" python -m renderer ...`.)*

2. **Recommended 4-step workflow (Progressive Disclosure — never load all JSONs at once)**:
   1. **Search by tags**: discover matching theme palettes, components, and layouts:
      ```bash
      PYTHONPATH="<SKILL_DIR>" python -m renderer search --kind themes --tags 蓝色 汇报 --all
      PYTHONPATH="<SKILL_DIR>" python -m renderer search --kind components --tags 甘特图 金字塔 对比
      PYTHONPATH="<SKILL_DIR>" python -m renderer search --kind layouts --tags 架构图 流程
      ```
   2. **Inspect only chosen IDs** to see exact `content_schema`, `slots`, and `text_budget`:
      ```bash
      PYTHONPATH="<SKILL_DIR>" python -m renderer inspect --layout L40_pyramid_layers_page
      PYTHONPATH="<SKILL_DIR>" python -m renderer inspect --component C32_pyramid_layers
      ```
   3. **Compose content & render** (either preset `layout_id`s or dynamic `compose_layout_spec` pages in a single `deck.json`):
      ```bash
      PYTHONPATH="<SKILL_DIR>" python -m renderer render --input deck.json --out slides.pptx --strict
      ```
   4. **Verify QA output**: confirm `all_qa_passed: true` and `text_overflows: []` for every slide before returning the `.pptx` to the user. Keep generated output files in the user's workspace (never inside `SKILL_DIR`).

---

## 1. Core Design Redlines

1. **100% Domain-Agnostic (Zero Scenario Lock-In)**:
   - Every component and layout in `PPT-Atoms` is a **domain-neutral high-density visual atom**. Although some layouts originated from high-density academic or consulting decks, they apply equally to business reviews, technical architectures, product roadmaps, strategic plans, and research defenses.
   - **Themes and Components/Layouts are completely orthogonal**: pick any color theme, then freely mix and match any components from the entire library—never filter out a component because of its historical source template.
2. **Strict 3-Layer Separation**:
   - `themes/*.json`: owns hex colors, font families/sizes, canvas size, safe-area coordinates, and style `tags`.
   - `components/*.json`: **never hardcode hex colors (e.g. `#AB1E21`) or absolute inches**; reference `theme.colors.*` keys only.
   - `layouts/*.json`: `regions` must use normalized `0`–`1` ratios relative to the content box, with zero concrete colors, inches, or business copy.
3. **Search Before Creating**:
   - Before proposing a new component or layout, query `components/index.json` and `layouts/index.json` via `search`. Only add a new ID when `slots` or `regions` are structurally distinct; otherwise extend optional `params`.
4. **Never Bypass Schema or QA**:
   - Every theme/component/layout JSON must validate against `schemas/*.schema.json`, and every rendered slide must pass `QAReport` (`out_of_bounds`, `overlaps`, `non_theme_colors`).

---

## 2. Python API: Tag Search, Preset Layouts & Cross-Template Composition

### Tag Discovery

```python
from renderer import search_themes, search_components, search_layouts

themes = search_themes(["红色"])
blue_themes = search_themes(["蓝色", "汇报"], match_all=True)
comps = search_components(["甘特图", "大括号", "矩阵", "表格"])
layouts = search_layouts(["矩阵"])
```

### Mode A: Render Preset Layouts (Any Theme Swappable)

```python
from renderer import render_page, render_deck

result = render_page(
    theme_id="red-annual-report",  # swap freely: blue-academic / steel-indigo / sky-internet-blue
    layout_id="L16_roadmap_matrix",
    content={...},
    out_path="out.pptx",
)
```

### Mode B: Dynamically Compose Brand-New Layouts (`compose_layout_spec` + `compose_deck`)

Combine arbitrary components into custom row/column grids (automatically validated against `layout.schema.json` and checked by `QAReport`):

```python
from renderer import compose_layout_spec, compose_deck

spec = compose_layout_spec(
    layout_id="L98_hybrid_custom",
    include_header=True,
    header_params={"variant": "left_bar"},  # or "pill" / "open_numeral" / "full_bar"
    include_lead=False,
    include_conclusion=True,
    rows=[
        [
            {"key": "pyramid", "component": "C32_pyramid_layers", "weight": 0.56},
            {"key": "swot", "component": "C24_pros_cons_split", "weight": 0.44},
        ]
    ],
)

results = compose_deck(
    theme_id="sky-internet-blue",
    pages=[
        {"layout_spec": spec, "content": {...}},
        {"layout_id": "L44_funnel_conversion_page", "content": {...}},
    ],
    out_path="hybrid_deck.pptx",
)
```

---

## 3. Repository Maintenance & QA Test Suite

When adding new extracted templates or modifying `renderer/`, run the full test suite from `SKILL_DIR`:

```bash
pytest -v
```
