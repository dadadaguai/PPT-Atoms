<div align="center">

# PPT-Atoms

**领域通用、高信息密度、可校验、可测试的 PPT 设计体系数据仓库与自由组合渲染引擎**

[English](README.md) · **简体中文**

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/PPTX-python--pptx-D24726?style=for-the-badge&logo=googleslides&logoColor=white" alt="python-pptx" />
  <img src="https://img.shields.io/badge/pytest-14%20passed-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="pytest 14 passed" />
  <img src="https://img.shields.io/badge/JSON%20Schema-Validated-292929?style=for-the-badge&logo=json&logoColor=white" alt="JSON Schema Validated" />
  <a href="SKILL.md"><img src="https://img.shields.io/badge/AI%20Skill-SKILL.md-6E56CF?style=for-the-badge&logo=probot&logoColor=white" alt="AI Skill" /></a>
</p>

<p>
  <a href="themes/index.json"><img src="https://img.shields.io/badge/主题配色-9%20套-B91C1C?style=flat-square&logo=iconify&logoColor=white" alt="9 套主题" /></a>
  <a href="components/index.json"><img src="https://img.shields.io/badge/正交构件-37%20个-0F766E?style=flat-square&logo=storybook&logoColor=white" alt="37 个构件" /></a>
  <a href="layouts/index.json"><img src="https://img.shields.io/badge/通用版式-45%20套-1E40AF?style=flat-square&logo=diagramsdotnet&logoColor=white" alt="45 个版式" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-22C55E?style=flat-square&logo=opensourceinitiative&logoColor=white" alt="MIT License" /></a>
</p>

</div>

目前仓库已沉淀 **9 套主题配色**、**37 个正交通用构件** 与 **45 个通用版式**（全部完成去业务化处理与自动化渲染 QA 校验）。

---

## 核心理念

将高质量 PPT 排版经验从自然语言描述升级为**结构化数据 + 可执行渲染器**。无论原始模板来自何种行业（科研答辩、年终述职、商业汇报、技术方案），沉淀后的构件与版式均为**通用视觉原子**，可按标签检索并跨主题自由重组：

- **Theme（主题层）**：提供色值、字体、画布尺寸、内容区坐标及风格 `tags`（`themes/*.json`）。
- **Component（构件层）**：定义视觉元件的插槽（`slots`）、参数（只引用 `theme.*` 变量，严禁硬编码色值或英寸数）及文字预算（`text_budget`）（`components/*.json`）。
- **Layout（布局层）**：使用 `0–1` 相对比例坐标（`regions`）组合构件，声明 `content_schema` 和场景 `tags`（`layouts/*.json`）。

> 替换主题无需改动构件与布局；也可通过 `composer.compose_layout_spec` 按标签跨模板自由拼装全新版式。

---

## 主题库一览（9 套）

| 主题 ID | 名称 | 主色 | 规范英文标签（同时兼容中文检索别名） |
| --- | --- | --- | --- |
| `blue-academic` | 沉稳深海蓝 | `#0046A5` | `blue` · `formal` · `high-density` · `general` · `report` |
| `azure-horizon` | 现代湖青蓝 | `#0249A1` | `blue` · `modern` · `high-density` · `general` · `report` |
| `red-annual-report` | 正红高亮汇报 | `#AB1E21` | `red` · `formal` · `contrast` · `general` · `report` |
| `emerald-green` | 翠绿生机 | `#11754F` | `green` · `modern` · `high-density` · `general` · `report` |
| `forest-pine` | 松林墨绿 | `#005826` | `green` · `formal` · `business` · `general` · `report` |
| `navy-slate` | 海军藏青蓝 | `#1E4171` | `blue` · `navy` · `business` · `formal` · `general` · `report` |
| `cobalt-tech` | 科技钴蓝 | `#004AAD` | `blue` · `tech` · `modern` · `high-density` · `general` · `report` |
| `steel-indigo` | 钢青红撞色研发 | `#31589D` | `blue` · `indigo` · `contrast` · `tech` · `general` · `report` |
| `sky-internet-blue` | 浅蓝互联网逻辑风 | `#1A45D1` | `blue` · `sky` · `modern` · `tech` · `business` · `general` · `report` |

完整主题清单见 [themes/index.json](themes/index.json)。

---

## 代表性构件展示（精选 12 / 37）

所有构件均不绑定具体颜色或页面绝对坐标，支持任意主题渲染与按 `tags` 自由混搭（完整列表见 [components/index.json](components/index.json)）：

| 构件（ID / 名称 / Tags） | 渲染预览 | 构件（ID / 名称 / Tags） | 渲染预览 |
| --- | --- | --- | --- |
| **[C09_brace_tree](components/C09_brace_tree.json)**<br>大括号分解树形构件<br>`层级` `分解` `大括号` `结构图` | ![C09_brace_tree](components/thumbnails/C09_brace_tree.png) | **[C16_roadmap_matrix](components/C16_roadmap_matrix.json)**<br>行标签×多柱技术路线矩阵<br>`技术路线` `矩阵` `三栏` `对比` | ![C16_roadmap_matrix](components/thumbnails/C16_roadmap_matrix.png) |
| **[C17_gantt_timeline](components/C17_gantt_timeline.json)**<br>季度月份甘特进度图<br>`时间轴` `甘特图` `研究进度` `规划` | ![C17_gantt_timeline](components/thumbnails/C17_gantt_timeline.png) | **[C18_progress_cards](components/C18_progress_cards.json)**<br>里程碑配图与环形进度卡<br>`进度环` `占比` `指标卡` `里程碑` | ![C18_progress_cards](components/thumbnails/C18_progress_cards.png) |
| **[C20_kpi_grid](components/C20_kpi_grid.json)**<br>大数字关键指标网格卡<br>`数据` `指标` `大数字` `KPI` `网格` | ![C20_kpi_grid](components/thumbnails/C20_kpi_grid.png) | **[C24_pros_cons_split](components/C24_pros_cons_split.json)**<br>优劣势/优势与挑战双栏对比组<br>`优缺点` `对比` `SWOT` `挑战` | ![C24_pros_cons_split](components/thumbnails/C24_pros_cons_split.png) |
| **[C26_io_architecture](components/C26_io_architecture.json)**<br>输入-核心模块-输出系统架构图<br>`架构图` `输入输出` `流程图` `模型` | ![C26_io_architecture](components/thumbnails/C26_io_architecture.png) | **[C29_hub_four_quadrants](components/C29_hub_four_quadrants.json)**<br>中心圆核四向辐射布局组<br>`中心辐射` `四象限` `十字架构` `逻辑图` | ![C29_hub_four_quadrants](components/thumbnails/C29_hub_four_quadrants.png) |
| **[C30_gantt_bar_table](components/C30_gantt_bar_table.json)**<br>表格化横向进度条甘特表<br>`甘特图` `进度表` `表格` `排期` | ![C30_gantt_bar_table](components/thumbnails/C30_gantt_bar_table.png) | **[C32_pyramid_layers](components/C32_pyramid_layers.json)**<br>多层金字塔与说明对齐组<br>`金字塔` `层级` `结构图` `逻辑图` | ![C32_pyramid_layers](components/thumbnails/C32_pyramid_layers.png) |
| **[C33_concentric_rings](components/C33_concentric_rings.json)**<br>同心圆环与辐射节点组<br>`同心圆` `圈层` `辐射` `核心逻辑` | ![C33_concentric_rings](components/thumbnails/C33_concentric_rings.png) | **[C36_funnel_conversion](components/C36_funnel_conversion.json)**<br>漏斗转化链路流程组<br>`转化` `漏斗` `流程图` `用户旅程` | ![C36_funnel_conversion](components/thumbnails/C36_funnel_conversion.png) |

---

## 代表性布局展示（精选 12 / 45）

所有布局仅使用 `0–1` 相对比例定义区域，均通过 `jsonschema` 校验与极限超长文本压力测试（完整列表见 [layouts/index.json](layouts/index.json)）：

| 布局（ID / 名称 / Tags） | 页面预览 | 布局（ID / 名称 / Tags） | 页面预览 |
| --- | --- | --- | --- |
| **[L03_dual_panel_conclusion](layouts/L03_dual_panel_conclusion.json)**<br>导语+双栏复合卡片+底条结论页<br>`对比` `政策` `双栏` `成效展示` | ![L03_dual_panel_conclusion](layouts/thumbnails/L03_dual_panel_conclusion.png) | **[L16_roadmap_matrix](layouts/L16_roadmap_matrix.json)**<br>实色导语+技术路线三柱矩阵页<br>`技术路线` `矩阵` `规划` `对比` | ![L16_roadmap_matrix](layouts/thumbnails/L16_roadmap_matrix.png) |
| **[L18_gantt_and_progress](layouts/L18_gantt_and_progress.json)**<br>甘特进度时间轴与环形里程碑页<br>`研究进度` `时间轴` `甘特图` `占比` | ![L18_gantt_and_progress](layouts/thumbnails/L18_gantt_and_progress.png) | **[L24_timeline_and_kpis](layouts/L24_timeline_and_kpis.json)**<br>导语+多阶段里程碑时间轴与底标卡页<br>`时间轴` `里程碑` `发展历程` `指标` | ![L24_timeline_and_kpis](layouts/thumbnails/L24_timeline_and_kpis.png) |
| **[L29_pros_cons_showcase](layouts/L29_pros_cons_showcase.json)**<br>优劣势/优势与挑战对称双栏页<br>`优缺点` `对比` `SWOT` `挑战` | ![L29_pros_cons_showcase](layouts/thumbnails/L29_pros_cons_showcase.png) | **[L32_io_architecture_page](layouts/L32_io_architecture_page.json)**<br>实色导语+输入处理输出系统架构页<br>`架构图` `系统设计` `模型` `输入输出` | ![L32_io_architecture_page](layouts/thumbnails/L32_io_architecture_page.png) |
| **[L37_hub_four_quadrants](layouts/L37_hub_four_quadrants.json)**<br>中心圆核四向辐射架构页<br>`中心辐射` `四象限` `十字架构` `逻辑图` | ![L37_hub_four_quadrants](layouts/thumbnails/L37_hub_four_quadrants.png) | **[L38_gantt_bar_table](layouts/L38_gantt_bar_table.json)**<br>表格化横向进度条甘特排期页<br>`甘特图` `进度表` `排期` `表格` | ![L38_gantt_bar_table](layouts/thumbnails/L38_gantt_bar_table.png) |
| **[L40_pyramid_layers_page](layouts/L40_pyramid_layers_page.json)**<br>竖条页眉+多层金字塔与说明页<br>`金字塔` `层级` `结构图` `策略` | ![L40_pyramid_layers_page](layouts/thumbnails/L40_pyramid_layers_page.png) | **[L43_lifecycle_stages_page](layouts/L43_lifecycle_stages_page.json)**<br>竖条页眉+多阶段生命周期柱卡页<br>`生命周期` `阶段演进` `柱状阶梯` `规划` | ![L43_lifecycle_stages_page](layouts/thumbnails/L43_lifecycle_stages_page.png) |
| **[L44_funnel_conversion_page](layouts/L44_funnel_conversion_page.json)**<br>竖条页眉+漏斗转化链路页<br>`转化` `漏斗` `流程图` `用户旅程` | ![L44_funnel_conversion_page](layouts/thumbnails/L44_funnel_conversion_page.png) | **[L45_hub_mindmap_page](layouts/L45_hub_mindmap_page.json)**<br>竖条页眉+树状逻辑拆解导图页<br>`树状导图` `因果拆解` `思维导图` `逻辑图` | ![L45_hub_mindmap_page](layouts/thumbnails/L45_hub_mindmap_page.png) |

---

## 目录结构

```text
PPT-Atoms/
├── SKILL.md                     # 给 AI 阅读的检索、自由组合与 QA 指南
├── schemas/                     # JSON Schema 校验定义
│   ├── theme.schema.json
│   ├── component.schema.json
│   └── layout.schema.json
├── themes/                      # 9 套主题配色（含 index.json 与 _template.json）
├── components/                  # 37 个通用构件（含 index.json 与 thumbnails/）
├── layouts/                     # 45 个通用版式（含 index.json 与 thumbnails/）
├── renderer/                    # 渲染引擎、自由组合器、文字预算与自动化 QA
│   ├── engine.py
│   ├── composer.py              # 按 tag 检索与动态跨模板拼装
│   ├── media_extractor.py       # DOCX/PDF/PPTX/XLSX 图表与截图提取（附上下文/chart_data/可选 OCR）
│   ├── ooxml_charts.py          # 零外部依赖 OOXML 图表解析与高清 PNG 预览渲染器
│   ├── pptx_helpers.py          # Painter 主题感知绘图层（默认原比例完整展示不裁图）
│   ├── text_budget.py
│   ├── qa.py
│   └── components/
├── analysis/                    # PPT 分析报告模板与历史归档
│   ├── TEMPLATE.md
│   └── archive/
├── examples/                    # 纯通用占位内容与演示输出（含跨模板混搭示例）
├── tests/                       # Schema 校验、全版式极限压力与混搭测试
│   └── test_layouts.py
└── CHANGELOG.md
```

---

## 快速开始

### 1. 作为通用 AI Skill 一键导入（推荐）

本仓库根目录的 [SKILL.md](SKILL.md) 遵循通用 **Agent Skills** 规范，原生兼容 **Claude Code、Codex、Antigravity、Cursor、Trae、CodeBuddy、Qoder、OpenCode、Pi、Gemini CLI** 等主流 AI 编程工具，无需绑定特定插件体系。

**方式 A：使用通用 `skills` CLI 一键安装：**

```bash
npx skills add dadadaguai/PPT-Atoms
```

**方式 B：一条命令直接 `git clone` 到任意 Agent 的 `skills/` 目录：**

```bash
# 项目级共享目录（兼容 Antigravity / Codex / Claude Code / Cursor / Trae / CodeBuddy / Qoder / OpenCode 等）
git clone https://github.com/dadadaguai/PPT-Atoms.git .agents/skills/ppt-atoms
pip install -e .agents/skills/ppt-atoms

# 也可直接克隆到对应 Agent 的全局 skills 目录，例如：
# git clone https://github.com/dadadaguai/PPT-Atoms.git ~/.claude/skills/ppt-atoms
# git clone https://github.com/dadadaguai/PPT-Atoms.git ~/.codex/skills/ppt-atoms
```

**方式 C：一键打包精简 Skill `.zip`（约 130 KB，根级直出 `SKILL.md`，适配 Trae / Claude 上传窗口）：**

```bash
ppt-atoms pack-skill --out ppt-atoms-skill.zip --format flat --include-examples
```

导入后，Agent 会自动识别 [SKILL.md](SKILL.md)，支持在**任意业务项目目录**下按标签检索构件与版式，并直接把 `.pptx` 渲染输出到当前工作区。

---

### 2. 本地 CLI 与 Python 库调用

```bash
# 安装依赖（Python 3.10+）
pip install -e ".[dev]"

# 从 Word / 论文 PDF / PPTX / Excel / 图片目录提取插图、原生图表与上下文清单（与上层 AI 多模态能力双轨印证）
ppt-atoms extract-media --input ./materials --out ./extracted_media

# 一键浏览目录（无图汇报加 --no-media）、按英文/中文标签检索、查看可运行示例并严格 QA 出图
ppt-atoms catalog
ppt-atoms search --kind components --tags pyramid funnel
ppt-atoms inspect --layout L40_pyramid_layers_page
ppt-atoms render --input examples/demo_pB_content.json --out out.pptx --strict

# 新增原子后一键重建 index.json 并运行全量测试
ppt-atoms sync-index
pytest -v
```

### 按标签检索与跨模板自由组合示例

```python
from renderer import (
    compose_layout_spec,
    compose_page,
    search_components,
    search_themes,
)

# 1. 按英文规范标签检索主题与构件（同时向下兼容中文别名如 "红色" / "优缺点"）
themes = search_themes(["red"])
comps = search_components(["kpi", "pros-cons"])

# 2. 跨模板自由拼装全新版式（无需局限于已有 layouts/*.json）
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

## 新增 PPT 入库标准流程

1. **提供素材**：准备完整 PPT 或逐页截图。
2. **产出分析报告**：按 [analysis/TEMPLATE.md](analysis/TEMPLATE.md) 模板输出主题/构件/布局判定，并存档至 `analysis/archive/`。
3. **人工确认去重**：复核“建议复用”条目，优先扩展参数而非重复新建相似构件/版式。
4. **生成 JSON**：按分析报告中的指令生成对应 `themes/`、`components/`、`layouts/` JSON 文件（严禁具体内容与硬编码色值）。
5. **本地校验三连**：Schema 校验 → 正常/极限内容渲染 → 自动化 QA（防溢出、防越界、防硬编码色值）与原图比对。
6. **提交入库**：更新各层 `index.json` 与 `CHANGELOG.md` 后提交。

---

## 路线图

- [x] **阶段一（MVP 验证）**：搭建仓库骨架，跑通首批版式的全链路（数据 → 渲染 → 测试）。
- [x] **阶段二（打标与预算）**：完善三层 `tags` 检索体系、领域通用化与 `text_budget` 校准。
- [x] **阶段三（批量沉淀与自由组合）**：沉淀 9 套主题、37 个正交构件、45 个通用版式，上线 `composer` 跨模板自由拼装引擎。
- [ ] **阶段四（持续迭代）**：持续喂入不同风格 PPT 与图表类型，按标准六步循环扩展并优化去重。
