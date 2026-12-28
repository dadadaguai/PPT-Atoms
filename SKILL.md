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

`renderer/` automatically resolves `themes/`, `components/`, `layouts/`, and `schemas/` relative to the repository root (`ATOMS_DIR`), so you can run it from **any user project directory** (`cwd`) and write `.pptx` outputs directly into the user's workspace.

1. **Locate `ATOMS_DIR` & verify dependencies** (supports both full `.zip`/repo clone and standalone single-file `SKILL.md` imports):
   - **Case A (Full repo / `.zip` Skill import)**: `<SKILL_DIR>/renderer/` already exists -> set `ATOMS_DIR = <SKILL_DIR>`.
   - **Case B (Standalone `SKILL.md` single-file import)**: `<SKILL_DIR>/renderer/` is absent -> first check if `renderer` is already installed (`python -c "import pathlib, renderer; print(pathlib.Path(renderer.__file__).resolve().parent.parent)"`); if not found, clone once into a local cache (e.g. `~/.cache/ppt-atoms` on Unix or `%LOCALAPPDATA%\ppt-atoms` on Windows):
     ```bash
     git clone --depth 1 https://github.com/dadadaguai/PPT-Atoms.git ~/.cache/ppt-atoms
     ```
     and set `ATOMS_DIR = ~/.cache/ppt-atoms`.
   - **Ensure Python 3.10+ dependencies (`python-pptx`, `jsonschema`, `Pillow`)**:
     ```bash
     python -c "import pptx, jsonschema, PIL" || pip install -e "<ATOMS_DIR>"
     ```
     *(After `pip install -e "<ATOMS_DIR>"`, `ppt-atoms` is available globally; otherwise invoke with `PYTHONPATH="<ATOMS_DIR>" python -m renderer ...`.)*

2. **Recommended 5-step workflow (Progressive Disclosure — never load all JSONs at once)**:
   1. **Analyze material relationships first**: map every section's underlying logic (hierarchy, causal/contrast, sequence/schedule, system I/O flow, core-vs-satellite, quantitative evidence) and ensure slide-to-slide coherence before picking any layout.
   2. **Search by tags**: discover matching theme palettes, components, and layouts:
      ```bash
      PYTHONPATH="<ATOMS_DIR>" python -m renderer search --kind themes --tags 蓝色 汇报 --all
      PYTHONPATH="<ATOMS_DIR>" python -m renderer search --kind components --tags 甘特图 金字塔 对比
      PYTHONPATH="<ATOMS_DIR>" python -m renderer search --kind layouts --tags 架构图 流程
      ```
   3. **Inspect only chosen IDs** to see exact `content_schema`, `slots`, and `text_budget`:
      ```bash
      PYTHONPATH="<ATOMS_DIR>" python -m renderer inspect --layout L40_pyramid_layers_page
      PYTHONPATH="<ATOMS_DIR>" python -m renderer inspect --component C32_pyramid_layers
      ```
   4. **Compose dense content & render** (either preset `layout_id`s or multi-component compound `compose_layout_spec` pages in a single `deck.json`):
      ```bash
      PYTHONPATH="<ATOMS_DIR>" python -m renderer render --input deck.json --out slides.pptx --strict
      ```
   5. **Verify QA output**: confirm `all_qa_passed: true` and `text_overflows: []` for every slide before returning the `.pptx` to the user. Keep generated output files in the user's workspace (never inside `SKILL_DIR` or `ATOMS_DIR`).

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
5. **High Information Density & No "Top-Heavy / Hollow" Slides (高信息密度与防头重脚轻)**:
   - **Never ship empty or sparse containers**: Even a strong visual layout fails if cards/rows only hold 3-word slogans or thin one-liners ("布局好看但里面太空 / 头重脚轻"). Populate body slots with concrete mechanisms, quantified figures, constraints, milestones, and evidence aiming at ~**70%–95% of each slot's `text_budget`** without exceeding QA overflow bounds.
   - **Keep visual & informational weight balanced**: Avoid grand titles/lead banners paired with hollow body boxes, and keep sibling cards/columns comparable in density. If one structure leaves too much whitespace or under-utilizes the slide, compose multiple complementary components (`compose_layout_spec`, e.g., diagram + KPIs/timeline/pros-cons) so every region pulls real weight.
6. **Logical Rigor & Material-Relationship Mapping (逻辑通顺与材料关联分析)**:
   - **Match structure to true logic**: Analyze how facts relate *before* selecting components—use trees/pyramids (`C09`, `C32`, `C37`) for hierarchy/decomposition, arrow/comparison/split modules (`C10`, `C22`, `C24`) for contrast or problem-to-action pairs, timelines/Gantts/stages (`C17`, `C30`, `C31`, `C35`) for phasing, I/O/funnels (`C26`, `C27`, `C36`) for workflows, and radial/Venn (`C29`, `C33`, `C34`) for core-satellite synergy.
   - **Close the reasoning loop on every slide & across the deck**: Header states the page's core claim, lead synthesizes the takeaway, body proves it through structured evidence, and the bottom conclusion bar anchors the next step or implication. Across slides, preserve clear narrative flow rather than disconnected fact dumps.
7. **Deck-Wide Style Consistency & Image Discipline (全套统一性与无图避坑)**:
   - **Lock one header style per deck**: Pick a single `C05_section_header` `variant` (`full_bar`, `pill`, `open_numeral`, or `left_bar`) for all content slides in a presentation—never mix header styles across content pages.
   - **Never use image-slot components without real images**: Unless real local `.png`/`.jpg` paths exist (`path`), avoid figure/image-heavy layouts (`C13`–`C15`, `C18` photo cards, `C11` figure slots, `panel_card.media`, `C26.process_media`); choose pure structural/data components (`C07` text mode, `C09`, `C10`, `C12`, `C16`, `C17`, `C20`–`C37`, `C35_lifecycle_stages`).
   - **Prevent narrow-column wrap fragmentation & orphan lines**: In 4–5 narrow columns, write crisp, dense bullets sized for narrow width without leaving the lower 40% blank; keep `C08_tag_conclusion_bar` takeaways concise (`<= 38` Chinese chars) so a single trailing character never wraps onto line 2.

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
