<div align="center">

# PPT-Atoms

**A Domain-Agnostic, High-Information-Density, Schema-Validated PPT Design System & Free-Composition Engine**

**English** · [简体中文](README.zh-CN.md)

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/PPTX-python--pptx-D24726?style=for-the-badge&logo=googleslides&logoColor=white" alt="python-pptx" />
  <img src="https://img.shields.io/badge/pytest-14%20passed-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="pytest 14 passed" />
  <img src="https://img.shields.io/badge/JSON%20Schema-Validated-292929?style=for-the-badge&logo=json&logoColor=white" alt="JSON Schema Validated" />
  <a href="SKILL.md"><img src="https://img.shields.io/badge/AI%20Skill-SKILL.md-6E56CF?style=for-the-badge&logo=probot&logoColor=white" alt="AI Skill" /></a>
</p>

<p>
  <a href="themes/index.json"><img src="https://img.shields.io/badge/Themes-9%20Palettes-B91C1C?style=flat-square&logo=iconify&logoColor=white" alt="9 Themes" /></a>
  <a href="components/index.json"><img src="https://img.shields.io/badge/Components-37%20Atoms-0F766E?style=flat-square&logo=storybook&logoColor=white" alt="37 Components" /></a>
  <a href="layouts/index.json"><img src="https://img.shields.io/badge/Layouts-45%20Grids-1E40AF?style=flat-square&logo=diagramsdotnet&logoColor=white" alt="45 Layouts" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22C55E?style=flat-square&logo=opensourceinitiative&logoColor=white" alt="MIT License" /></a>
</p>

</div>

PPT-Atoms currently ships **9 color themes**, **37 orthogonal components**, and **45 reusable layouts** — all stripped of domain-specific business copy and verified end-to-end by automated geometry/overflow/color QA checks.

---

## Core Architecture

Rather than describing slide craft in fragile prose, PPT-Atoms encodes high-density presentation design into **structured JSON atoms + an executable `python-pptx` renderer**. Regardless of whether a source deck came from academic defenses, executive reviews, product roadmaps, or consulting reports, every extracted atom is **domain-agnostic**, searchable via `tags`, and freely composable across themes:

- **Theme Layer (`themes/*.json`)**: Defines semantic color tokens, font families/sizes, 16:9 canvas dimensions, content safe-area bounds, and style `tags`.
- **Component Layer (`components/*.json`)**: Declares visual slots (`slots`), theme-token parameters (strictly zero hardcoded hex colors or absolute inches), and `text_budget` overflow policies.
- **Layout Layer (`layouts/*.json`)**: Composes components using normalized `0–1` bounding boxes (`regions`), declares `content_schema`, and tags applicable scenarios.

> Swap themes with zero edits to components or layouts — or synthesize brand-new layouts dynamically via `composer.compose_layout_spec`.

---

## Theme Library (9 Palettes)

| Theme ID | Name | Primary | Canonical Tags |
| --- | --- | --- | --- |
| `blue-academic` | Deep Ocean Blue | `#0046A5` | `blue` · `formal` · `high-density` · `general` · `report` |
| `azure-horizon` | Modern Azure | `#0249A1` | `blue` · `modern` · `high-density` · `general` · `report` |
| `red-annual-report` | Executive Crimson | `#AB1E21` | `red` · `formal` · `contrast` · `general` · `report` |
| `emerald-green` | Emerald Fresh | `#11754F` | `green` · `modern` · `high-density` · `general` · `report` |
| `forest-pine` | Pine Slate Green | `#005826` | `green` · `formal` · `business` · `general` · `report` |
| `navy-slate` | Consulting Navy | `#1E4171` | `blue` · `navy` · `business` · `formal` · `general` · `report` |
| `cobalt-tech` | Cobalt Tech Blue | `#004AAD` | `blue` · `tech` · `modern` · `high-density` · `general` · `report` |
| `steel-indigo` | Steel Indigo Contrast | `#31589D` | `blue` · `indigo` · `contrast` · `tech` · `general` · `report` |
| `sky-internet-blue` | Sky Internet Logic | `#1A45D1` | `blue` · `sky` · `modern` · `tech` · `business` · `general` · `report` |

See the full registry in [themes/index.json](themes/index.json).

---

## Featured Components (12 / 37)

Every component is color-agnostic and coordinate-independent, ready for rendering under any theme or cross-template remixing via `tags` (full catalog in [components/index.json](components/index.json)):

| Component (ID / Name / Tags) | Preview | Component (ID / Name / Tags) | Preview |
| --- | --- | --- | --- |
| **[C09_brace_tree](components/C09_brace_tree.json)**<br>Brace Decomposition Tree<br>`层级` `分解` `大括号` `结构图` | ![C09_brace_tree](components/thumbnails/C09_brace_tree.png) | **[C16_roadmap_matrix](components/C16_roadmap_matrix.json)**<br>Row-Labeled Multi-Column Matrix<br>`技术路线` `矩阵` `三栏` `对比` | ![C16_roadmap_matrix](components/thumbnails/C16_roadmap_matrix.png) |
| **[C17_gantt_timeline](components/C17_gantt_timeline.json)**<br>Quarterly Gantt Schedule<br>`时间轴` `甘特图` `研究进度` `规划` | ![C17_gantt_timeline](components/thumbnails/C17_gantt_timeline.png) | **[C18_progress_cards](components/C18_progress_cards.json)**<br>Milestone & Ring Progress Cards<br>`进度环` `占比` `指标卡` `里程碑` | ![C18_progress_cards](components/thumbnails/C18_progress_cards.png) |
| **[C20_kpi_grid](components/C20_kpi_grid.json)**<br>Big-Number KPI Grid<br>`数据` `指标` `大数字` `KPI` `网格` | ![C20_kpi_grid](components/thumbnails/C20_kpi_grid.png) | **[C24_pros_cons_split](components/C24_pros_cons_split.json)**<br>Pros vs. Cons / Challenge Split<br>`优缺点` `对比` `SWOT` `挑战` | ![C24_pros_cons_split](components/thumbnails/C24_pros_cons_split.png) |
| **[C26_io_architecture](components/C26_io_architecture.json)**<br>Input-Process-Output Architecture<br>`架构图` `输入输出` `流程图` `模型` | ![C26_io_architecture](components/thumbnails/C26_io_architecture.png) | **[C29_hub_four_quadrants](components/C29_hub_four_quadrants.json)**<br>Center Hub & 4-Quadrant Radiating Cards<br>`中心辐射` `四象限` `十字架构` `逻辑图` | ![C29_hub_four_quadrants](components/thumbnails/C29_hub_four_quadrants.png) |
| **[C30_gantt_bar_table](components/C30_gantt_bar_table.json)**<br>Tabular Horizontal Progress Gantt<br>`甘特图` `进度表` `表格` `排期` | ![C30_gantt_bar_table](components/thumbnails/C30_gantt_bar_table.png) | **[C32_pyramid_layers](components/C32_pyramid_layers.json)**<br>Multi-Tier Pyramid with Aligned Notes<br>`金字塔` `层级` `结构图` `逻辑图` | ![C32_pyramid_layers](components/thumbnails/C32_pyramid_layers.png) |
| **[C33_concentric_rings](components/C33_concentric_rings.json)**<br>Concentric Target Rings & Satellites<br>`同心圆` `圈层` `辐射` `核心逻辑` | ![C33_concentric_rings](components/thumbnails/C33_concentric_rings.png) | **[C36_funnel_conversion](components/C36_funnel_conversion.json)**<br>Multi-Stage Conversion Funnel Flow<br>`转化` `漏斗` `流程图` `用户旅程` | ![C36_funnel_conversion](components/thumbnails/C36_funnel_conversion.png) |

---

## Featured Layouts (12 / 45)

Every layout defines regions in `0–1` normalized coordinates and passes both `jsonschema` validation and extreme-length stress rendering tests (full catalog in [layouts/index.json](layouts/index.json)):

| Layout (ID / Name / Tags) | Preview | Layout (ID / Name / Tags) | Preview |
| --- | --- | --- | --- |
| **[L03_dual_panel_conclusion](layouts/L03_dual_panel_conclusion.json)**<br>Lead + Dual Composite Cards + Conclusion Bar<br>`对比` `政策` `双栏` `成效展示` | ![L03_dual_panel_conclusion](layouts/thumbnails/L03_dual_panel_conclusion.png) | **[L16_roadmap_matrix](layouts/L16_roadmap_matrix.json)**<br>Solid Lead + 3-Pillar Roadmap Matrix<br>`技术路线` `矩阵` `规划` `对比` | ![L16_roadmap_matrix](layouts/thumbnails/L16_roadmap_matrix.png) |
| **[L18_gantt_and_progress](layouts/L18_gantt_and_progress.json)**<br>Gantt Schedule + Ring Milestone Split<br>`研究进度` `时间轴` `甘特图` `占比` | ![L18_gantt_and_progress](layouts/thumbnails/L18_gantt_and_progress.png) | **[L24_timeline_and_kpis](layouts/L24_timeline_and_kpis.json)**<br>Lead + Horizontal Timeline + Bottom KPIs<br>`时间轴` `里程碑` `发展历程` `指标` | ![L24_timeline_and_kpis](layouts/thumbnails/L24_timeline_and_kpis.png) |
| **[L29_pros_cons_showcase](layouts/L29_pros_cons_showcase.json)**<br>Symmetric Pros & Cons Comparison<br>`优缺点` `对比` `SWOT` `挑战` | ![L29_pros_cons_showcase](layouts/thumbnails/L29_pros_cons_showcase.png) | **[L32_io_architecture_page](layouts/L32_io_architecture_page.json)**<br>Solid Lead + Input-Process-Output Diagram<br>`架构图` `系统设计` `模型` `输入输出` | ![L32_io_architecture_page](layouts/thumbnails/L32_io_architecture_page.png) |
| **[L37_hub_four_quadrants](layouts/L37_hub_four_quadrants.json)**<br>Center Hub & 4-Quadrant Architecture<br>`中心辐射` `四象限` `十字架构` `逻辑图` | ![L37_hub_four_quadrants](layouts/thumbnails/L37_hub_four_quadrants.png) | **[L38_gantt_bar_table](layouts/L38_gantt_bar_table.json)**<br>Tabular Horizontal Bar Gantt Page<br>`甘特图` `进度表` `排期` `表格` | ![L38_gantt_bar_table](layouts/thumbnails/L38_gantt_bar_table.png) |
| **[L40_pyramid_layers_page](layouts/L40_pyramid_layers_page.json)**<br>Left-Bar Header + Strategy Pyramid<br>`金字塔` `层级` `结构图` `策略` | ![L40_pyramid_layers_page](layouts/thumbnails/L40_pyramid_layers_page.png) | **[L43_lifecycle_stages_page](layouts/L43_lifecycle_stages_page.json)**<br>Left-Bar Header + 5-Stage Lifecycle Cards<br>`生命周期` `阶段演进` `柱状阶梯` `规划` | ![L43_lifecycle_stages_page](layouts/thumbnails/L43_lifecycle_stages_page.png) |
| **[L44_funnel_conversion_page](layouts/L44_funnel_conversion_page.json)**<br>Left-Bar Header + Conversion Funnel<br>`转化` `漏斗` `流程图` `用户旅程` | ![L44_funnel_conversion_page](layouts/thumbnails/L44_funnel_conversion_page.png) | **[L45_hub_mindmap_page](layouts/L45_hub_mindmap_page.json)**<br>Left-Bar Header + Tree Mindmap Decomposition<br>`树状导图` `因果拆解` `思维导图` `逻辑图` | ![L45_hub_mindmap_page](layouts/thumbnails/L45_hub_mindmap_page.png) |

---

## Repository Structure

```text
PPT-Atoms/
├── SKILL.md                     # Agent playbook for tag search, remixing, and QA
├── schemas/                     # JSON Schema definitions
│   ├── theme.schema.json
│   ├── component.schema.json
│   └── layout.schema.json
├── themes/                      # 9 color palettes (index.json & _template.json)
├── components/                  # 37 reusable components (index.json & thumbnails/)
├── layouts/                     # 45 reusable layouts (index.json & thumbnails/)
├── renderer/                    # Rendering engine, dynamic composer, text budget & QA
│   ├── engine.py
│   ├── composer.py              # Tag-based discovery & cross-template composition
│   ├── media_extractor.py       # DOCX/PDF/PPTX/XLSX image & chart extractor (with context & chart_data)
│   ├── ooxml_charts.py          # Zero-dependency OOXML chart XML parser & PNG preview renderer
│   ├── pptx_helpers.py          # Theme-aware Painter abstraction (fit=contain images)
│   ├── text_budget.py
│   ├── qa.py
│   └── components/
├── analysis/                    # Extraction report template & historical archives
│   ├── TEMPLATE.md
│   └── archive/
├── examples/                    # Domain-agnostic placeholder decks & outputs
├── tests/                       # Schema, extreme-length stress & cross-theme tests
│   └── test_layouts.py
└── CHANGELOG.md
```

---

## Quick Start

### 1. Import as a Universal AI Agent Skill (Recommended)

`PPT-Atoms` follows the open **Agent Skills (`SKILL.md`)** specification and works out of the box across **Claude Code, Codex, Antigravity, Cursor, Trae, CodeBuddy, Qoder, OpenCode, Pi, Gemini CLI**, and any `SKILL.md`-compatible agent.

**Option A — One-command install via the `skills` CLI:**

```bash
npx skills add dadadaguai/PPT-Atoms
```

**Option B — One-command `git clone` into any agent's `skills/` directory:**

```bash
# Project-level (shared across Antigravity / Codex / Claude Code / Cursor / Trae / CodeBuddy / Qoder / OpenCode)
git clone https://github.com/dadadaguai/PPT-Atoms.git .agents/skills/ppt-atoms
pip install -e .agents/skills/ppt-atoms

# Or clone directly into a specific agent's global skills folder, e.g.:
# git clone https://github.com/dadadaguai/PPT-Atoms.git ~/.claude/skills/ppt-atoms
# git clone https://github.com/dadadaguai/PPT-Atoms.git ~/.codex/skills/ppt-atoms
```

**Option C — Build a lightweight Skill `.zip` (~130 KB, root-level `SKILL.md`) for Trae / Claude Desktop uploaders:**

```bash
ppt-atoms pack-skill --out ppt-atoms-skill.zip --format flat --include-examples
```

Once installed, the agent reads [SKILL.md](SKILL.md), searches atoms on demand, and renders `.pptx` decks into your current project workspace without hardcoded paths.

---

### 2. Local CLI & Python Library Usage

```bash
# Install dependencies (Python 3.10+)
pip install -e ".[dev]"

# Extract images & native charts (with context + chart_data) from DOCX / PDF / PPTX / XLSX / folders
ppt-atoms extract-media --input ./materials --out ./extracted_media

# Browse compact catalog (--no-media only for pure-text decks), search by English/Chinese tags, inspect runnable examples, and render with strict QA
ppt-atoms catalog
ppt-atoms search --kind components --tags pyramid funnel
ppt-atoms inspect --layout L40_pyramid_layers_page
ppt-atoms render --input examples/demo_pB_content.json --out out.pptx --strict

# Rebuild index.json registries after adding new atoms, and run full test suite
ppt-atoms sync-index
pytest -v
```

### Tag-Based Discovery & Cross-Template Composition

```python
from renderer import (
    compose_layout_spec,
    compose_page,
    search_components,
    search_themes,
)

# 1. Discover themes and components by canonical English tags (Chinese aliases also supported)
themes = search_themes(["red"])
comps = search_components(["kpi", "pros-cons"])

# 2. Dynamically compose a brand-new layout across existing atoms
spec = compose_layout_spec(
    layout_id="L99_custom_qbr",
    include_header=True,
    header_params={"variant": "full_bar"},
    rows=[
        [
            {"key": "kpis", "component": "C20_kpi_grid", "weight": 0.35},
            {"key": "swot", "component": "C24_pros_cons_split", "weight": 0.65},
        ]
    ],
)

result = compose_page("red-annual-report", spec, content={...}, out_path="examples/out.pptx")
```

---

## Standard Ingestion Workflow

1. **Collect Source**: Prepare the target PPTX deck or slide-by-slide screenshots.
2. **Draft Extraction Report**: Analyze Theme / Component / Layout decisions using [analysis/TEMPLATE.md](analysis/TEMPLATE.md) and archive under `analysis/archive/`.
3. **Deduplicate & Reuse**: Prefer parameterizing existing components/layouts before adding new primitives.
4. **Author JSON & Renderers**: Generate `themes/`, `components/`, `layouts/` JSON definitions with strictly zero domain copy or hardcoded hex colors.
5. **Run Verification Suite**: JSON Schema validation -> normal & extreme-length rendering -> automated QA (overlap, out-of-bounds, non-theme colors) + side-by-side visual comparison.
6. **Commit & Changelog**: Sync all `index.json` registries, update `CHANGELOG.md`, and commit.

---

## Roadmap

- [x] **Phase 1 (MVP)**: Scaffold repository and validate end-to-end JSON-to-PPTX pipeline.
- [x] **Phase 2 (Tagging & Budgets)**: Establish 3-layer `tags` taxonomy, domain neutrality, and `text_budget` overflow protection.
- [x] **Phase 3 (Catalog Scaling & Composer)**: Curate 9 themes, 37 orthogonal components, 45 layouts, and launch `composer` free-composition engine.
- [ ] **Phase 4 (Continuous Expansion)**: Continuously distill diverse visual styles and analytical diagrams following the 6-step ingestion workflow.
