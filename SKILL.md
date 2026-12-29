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

2. **Recommended 6-step workflow (Progressive Disclosure — never load all JSONs at once)**:
   1. **Dual-Track Visual Media Discovery & Cross-Verification (双轨提取、交叉印证、择优采用 — 不限制上层 AI 多模态能力边界)**: Whenever input materials contain `.docx`, `.pdf`, `.pptx`, `.xlsx`, or image files, **never silently drop strongly related figures or charts**, and **never let a deterministic script cap your own multimodal intelligence**. Run **two complementary tracks** and cross-verify:
      - **Track A — Agent-Native Multimodal / Tool Extraction (上层 AI 主动优先轨道)**: Take the initiative first using your own native multimodal reading, PDF/slide visual inspection, custom high-res cropping, Office export, or data-to-chart plotting (e.g. re-plotting Excel/PPT numeric tables in the deck's active theme colors). When your multimodal judgment produces cleaner framing, better multi-panel grouping, or sharper charts than heuristic extraction, prefer Track A.
      - **Track B — Deterministic `extract-media` Baseline (确定性全量保底轨道)**: Run `extract-media` on `.docx`, `.pdf`, `.pptx`, `.xlsx`, or image folders to guarantee 100% recall of embedded screenshots, vector PDF figures, and native PowerPoint/Excel charts (complete with `chart_data`, filenames, headings/sheet/slide titles, captions, surrounding context, pixel aspect ratios, and optional `--ocr`):
        ```bash
        PYTHONPATH="<ATOMS_DIR>" python -m renderer extract-media --input "<SOURCE_PATH>" --out "<WORK_DIR>/extracted_media"
        # Add --ocr if your agent runtime cannot inspect images directly
        ```
      - **Cross-Verify & Pick the Winner (双轨交叉印证，择优落位)**: Reconcile Track A against `media_manifest.json` so no high-value figure/chart (architecture/flow, UI demo, benchmark curve, Excel/PPT chart, before-vs-after comparison) is missed; for each candidate, compare Track A vs Track B on clarity, completeness, and semantic fit and keep the better asset (or re-plot `chart_data` in theme colors). Then match `orientation`/`aspect_ratio` to the right slot (`landscape` -> wide panel or `L05`/`L06`/`L08`/`L15`/`L23`/`L32`/`L33`; `portrait` -> tall left/right panel `L12`/`L20` or composed narrow column; 2+ related figures -> `media_layout: "row"` / `L09`/`L11`/`L28`). Keep default `fit: "contain"` so charts and diagrams are **never center-cropped**. Only pass `--no-media` when zero relevant visuals exist.
   2. **Analyze material relationships**: map every section's underlying logic (hierarchy, causal/contrast, sequence/schedule, system I/O flow, core-vs-satellite, quantitative evidence) and ensure slide-to-slide coherence before picking any layout.
   3. **Discover catalog & search by canonical English tags** (Chinese aliases also supported; pass `--no-media` *only* for pure-text/data decks; `catalog` includes `required_keys` directly):
      ```bash
      PYTHONPATH="<ATOMS_DIR>" python -m renderer catalog
      PYTHONPATH="<ATOMS_DIR>" python -m renderer search --kind themes --tags blue report --all
      PYTHONPATH="<ATOMS_DIR>" python -m renderer search --kind components --tags gantt pyramid comparison
      PYTHONPATH="<ATOMS_DIR>" python -m renderer search --kind layouts --tags media architecture flow
      ```
   4. **Inspect only chosen IDs** to see exact `content_schema`, `slot_schema`, `text_budget`, AND a verified runnable **`example_payload`**:
      ```bash
      PYTHONPATH="<ATOMS_DIR>" python -m renderer inspect --layout L08_figure_left_cards_steps_right
      PYTHONPATH="<ATOMS_DIR>" python -m renderer inspect --component C07_panel_card
      ```
   5. **Compose dense content (with real media slots or custom `"compose"` media panels) & render with unified deck style**: Inside a single pure-JSON `deck.json`, freely mix preset `layout_id` pages AND declarative `"compose"` pages (including composing `C07_panel_card` with `"media": [{"path": "...", "caption": "..."}]` beside any KPI/table/pros-cons/flow component — no Python code required! `render` automatically unifies `section_header` style across all content slides):
      ```json
      {
        "theme_id": "cobalt-tech",
        "deck_style": { "header_variant": "full_bar" },
        "pages": [
          {
            "compose": {
              "layout_id": "L99_custom_media_mix",
              "include_header": true,
              "include_conclusion": true,
              "rows": [[
                { "key": "figure_card", "component": "C07_panel_card", "weight": 0.56, "params": { "media_h_ratio": 0.72 } },
                { "key": "analysis", "component": "C24_pros_cons_split", "weight": 0.44 }
              ]]
            },
            "content": { "header": {...}, "figure_card": { "header": "...", "media": [{"path": "/abs/fig.png", "caption": "..."}], "points": [...] }, "analysis": {...}, "conclusion": {...} }
          }
        ]
      }
      ```
      ```bash
      PYTHONPATH="<ATOMS_DIR>" python -m renderer render --input deck.json --out slides.pptx --strict
      ```
   6. **Mandatory Final Self-Review Gate (最后一道自检判定)**: Inspect the JSON output of `render --strict` before delivering `.pptx`:
      - Confirm `strict_qa_passed: true`, `all_qa_passed: true`, and `text_overflows: []`.
      - Inspect `deck_qa.font_issues` (must be `[]`: every content slide stays within **12–32pt** and sibling items share uniform font sizes).
      - Inspect `deck_qa.hollow_regions`, `deck_qa.severe_hollow_regions`, and `deck_qa.imbalanced_siblings`: if ANY large content card has low text fill (`< 22%`) or one sibling column is much emptier than its neighbors ("头重脚轻 / 大框太空"), **revise content density or swap to a tighter layout and re-render** before returning the deck.
      - Inspect `deck_qa.header_inconsistency` and `deck_qa.placeholder_leaks` (pure-text decks must have zero dashed missing-image placeholders).
      - Keep generated output files in the user's workspace (never inside `SKILL_DIR` or `ATOMS_DIR`).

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
7. **Deck-Wide Style Consistency, 12–32pt Readability & Image Discipline (全套统一、12–32pt 字号与无图避坑)**:
   - **Lock one header style per deck**: `render_deck` / `compose_deck` automatically unifies `C05_section_header` across all content slides (override optionally via `deck_style: {"header_variant": "full_bar" | "pill" | "open_numeral" | "left_bar"}`). Never mix multiple theme palettes or inconsistent module header styles inside one deck.
   - **Enforce 12–32pt presentation typography**: Keep all content-slide readable text in **12–32pt** (body/bullets/tables `12–18pt`, slide titles `24–32pt`; only cover heroes and KPI big numerals exceed 32pt). Sibling items in the same list/table/row must share uniform font sizes—never ship shrunk `9–10pt` text.
   - **Dual-Track Multimodal Grounding & Full-Ratio Image Discipline (双轨印证、主动权给 AI、原比例完整展示)**: All 45 layouts (including 21 `media`-tagged layouts) and free-composable `C07_panel_card` media slots remain fully available. Whenever input materials include `.docx`, `.pdf`, `.pptx`, `.xlsx`, or local images, **give the upstream AI first initiative** with its own multimodal vision/plotting tools while cross-checking against deterministic `extract-media` (`media_manifest.json` + `chart_data`), pick the higher-quality asset per figure, and place it into an aspect-ratio-matched slot (`fit: "contain"` default guarantees zero chart cropping). Only pass `--no-media` for pure-text/data decks with no relevant visuals so no dashed placeholder leaks onto slides.
   - **Pair TOC & chapter transitions properly (目录与章节过渡成对闭环)**: Never highlight only Chapter 1 (`active_index: 0`) on an opening TOC and then jump through Chapters 2–5 with zero transition slides. Choose one of two clean patterns:
     - *Progressive chapter transitions*: repeat `L02_toc_sidebar` before each major section with `active_index: 0, 1, 2, ...` (or open with `active_index: -1` + insert `L35_section_divider` before each section).
     - *Compact deck without per-chapter dividers*: set `active_index: -1` on `L02_toc_sidebar` so all chapters render equally readable instead of dimming Chapters 2–N.
   - **Harmonize multi-box proportions & prevent orphan lines**: Keep sibling columns/rows visually balanced in width and height (never pair a huge box with a sliver), fill narrow columns cleanly, and keep `C08_tag_conclusion_bar` takeaways concise (`<= 38` Chinese chars).

---

## 2. Python API: Tag Search, Preset Layouts & Cross-Template Composition

### Tag Discovery

```python
from renderer import search_themes, search_components, search_layouts

themes = search_themes(["red"])
blue_themes = search_themes(["blue", "report"], match_all=True)
comps = search_components(["gantt", "tree", "matrix", "table"])
layouts = search_layouts(["matrix"])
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
