# PPT-Atoms

一个**领域通用、高信息密度、可校验、可测试**的 PPT 设计体系数据仓库（Theme + Component + Layout 三层原子模型）及自由组合渲染引擎。

目前仓库已沉淀 **7 套主题配色**、**27 个正交通用构件** 与 **34 个通用版式**（全部完成去业务化处理与自动化渲染 QA 校验）。

## 核心理念

将高质量 PPT 排版经验从自然语言描述升级为**结构化数据 + 可执行渲染器**。无论原始模板来自何种行业（科研答辩、年终述职、商业汇报、技术方案），沉淀后的构件与版式均为**通用视觉原子**，可按标签检索并跨主题自由重组：

- **Theme（主题层）**：提供色值、字体、画布尺寸、内容区坐标及风格 `tags`（`themes/*.json`）。
- **Component（构件层）**：定义视觉元件的插槽（`slots`）、参数（只引用 `theme.*` 变量，严禁硬编码色值或英寸数）及文字预算（`text_budget`）（`components/*.json`）。
- **Layout（布局层）**：使用 `0–1` 相对比例坐标（`regions`）组合构件，声明 `content_schema` 和场景 `tags`（`layouts/*.json`）。

> 替换主题无需改动构件与布局；也可通过 `composer.compose_layout_spec` 按标签跨模板自由拼装全新版式。

---

## 主题库一览（7 套）

| 主题 ID | 名称 | 主色 | 风格与适用标签 |
| --- | --- | --- | --- |
| `blue-academic` | 沉稳深海蓝 | `#0046A5` | `蓝色` · `深蓝` · `汇报` · `通用` · `庄重` · `正式` |
| `azure-horizon` | 现代湖青蓝 | `#0249A1` | `蓝色` · `湖蓝` · `青蓝` · `汇报` · `通用` · `现代` |
| `red-annual-report` | 正红高亮汇报 | `#AB1E21` | `红色` · `汇报` · `年终汇报` · `通用` · `政企` · `高亮` |
| `emerald-green` | 翠绿生机 | `#11754F` | `绿色` · `翠绿` · `汇报` · `通用` · `生态` · `高密度` |
| `forest-pine` | 松林墨绿 | `#005826` | `绿色` · `墨绿` · `深绿` · `汇报` · `通用` · `稳重` |
| `navy-slate` | 海军藏青蓝 | `#1E4171` | `蓝色` · `藏青` · `海军蓝` · `汇报` · `通用` · `商务` · `咨询` |
| `cobalt-tech` | 科技钴蓝 | `#004AAD` | `蓝色` · `科技蓝` · `钴蓝` · `汇报` · `通用` · `现代` · `数据` |

完整主题清单见 [themes/index.json](themes/index.json)。

---

## 代表性构件展示（精选 8 / 27）

所有构件均不绑定具体颜色或页面绝对坐标，支持任意主题渲染与按 `tags` 自由混搭（完整列表见 [components/index.json](components/index.json)）：

| 构件（ID / 名称 / Tags） | 渲染预览 | 构件（ID / 名称 / Tags） | 渲染预览 |
| --- | --- | --- | --- |
| **[C09_brace_tree](components/C09_brace_tree.json)**<br>大括号分解树形构件<br>`层级` `分解` `大括号` `结构图` | ![C09_brace_tree](components/thumbnails/C09_brace_tree.png) | **[C16_roadmap_matrix](components/C16_roadmap_matrix.json)**<br>行标签×多柱技术路线矩阵<br>`技术路线` `矩阵` `三栏` `对比` | ![C16_roadmap_matrix](components/thumbnails/C16_roadmap_matrix.png) |
| **[C17_gantt_timeline](components/C17_gantt_timeline.json)**<br>季度月份甘特进度图<br>`时间轴` `甘特图` `研究进度` `规划` | ![C17_gantt_timeline](components/thumbnails/C17_gantt_timeline.png) | **[C18_progress_cards](components/C18_progress_cards.json)**<br>里程碑配图与环形进度卡<br>`进度环` `占比` `指标卡` `里程碑` | ![C18_progress_cards](components/thumbnails/C18_progress_cards.png) |
| **[C20_kpi_grid](components/C20_kpi_grid.json)**<br>大数字关键指标网格卡<br>`数据` `指标` `大数字` `KPI` `网格` | ![C20_kpi_grid](components/thumbnails/C20_kpi_grid.png) | **[C22_arrow_pair_rows](components/C22_arrow_pair_rows.json)**<br>左右箭头成对映射行列表<br>`对比` `因果` `问题对策` `演进` | ![C22_arrow_pair_rows](components/thumbnails/C22_arrow_pair_rows.png) |
| **[C24_pros_cons_split](components/C24_pros_cons_split.json)**<br>优劣势/优势与挑战双栏对比组<br>`优缺点` `对比` `SWOT` `挑战` | ![C24_pros_cons_split](components/thumbnails/C24_pros_cons_split.png) | **[C26_io_architecture](components/C26_io_architecture.json)**<br>输入-核心模块-输出系统架构图<br>`架构图` `输入输出` `流程图` `模型` | ![C26_io_architecture](components/thumbnails/C26_io_architecture.png) |

---

## 代表性布局展示（精选 8 / 34）

所有布局仅使用 `0–1` 相对比例定义区域，均通过 `jsonschema` 校验与极限超长文本压力测试（完整列表见 [layouts/index.json](layouts/index.json)）：

| 布局（ID / 名称 / Tags） | 页面预览 | 布局（ID / 名称 / Tags） | 页面预览 |
| --- | --- | --- | --- |
| **[L03_dual_panel_conclusion](layouts/L03_dual_panel_conclusion.json)**<br>导语+双栏复合卡片+底条结论页<br>`对比` `政策` `双栏` `成效展示` | ![L03_dual_panel_conclusion](layouts/thumbnails/L03_dual_panel_conclusion.png) | **[L16_roadmap_matrix](layouts/L16_roadmap_matrix.json)**<br>实色导语+技术路线三柱矩阵页<br>`技术路线` `矩阵` `规划` `对比` | ![L16_roadmap_matrix](layouts/thumbnails/L16_roadmap_matrix.png) |
| **[L18_gantt_and_progress](layouts/L18_gantt_and_progress.json)**<br>甘特进度时间轴与环形里程碑页<br>`研究进度` `时间轴` `甘特图` `占比` | ![L18_gantt_and_progress](layouts/thumbnails/L18_gantt_and_progress.png) | **[L22_two_by_two_cards](layouts/L22_two_by_two_cards.json)**<br>导语+四象限2×2网格卡片页<br>`四象限` `2x2` `多维梳理` `汇报` | ![L22_two_by_two_cards](layouts/thumbnails/L22_two_by_two_cards.png) |
| **[L24_timeline_and_kpis](layouts/L24_timeline_and_kpis.json)**<br>导语+多阶段里程碑时间轴与底标卡页<br>`时间轴` `里程碑` `发展历程` `指标` | ![L24_timeline_and_kpis](layouts/thumbnails/L24_timeline_and_kpis.png) | **[L29_pros_cons_showcase](layouts/L29_pros_cons_showcase.json)**<br>优劣势/优势与挑战对称双栏页<br>`优缺点` `对比` `SWOT` `挑战` | ![L29_pros_cons_showcase](layouts/thumbnails/L29_pros_cons_showcase.png) |
| **[L32_io_architecture_page](layouts/L32_io_architecture_page.json)**<br>实色导语+输入处理输出系统架构页<br>`架构图` `系统设计` `模型` `输入输出` | ![L32_io_architecture_page](layouts/thumbnails/L32_io_architecture_page.png) | **[L34_chevron_steps_and_split](layouts/L34_chevron_steps_and_split.json)**<br>顶部工作流步骤条+左表+右结果图卡页<br>`工作流` `评估` `表格` `图文展示` | ![L34_chevron_steps_and_split](layouts/thumbnails/L34_chevron_steps_and_split.png) |

---

## 目录结构

```text
PPT-Atoms/
├── SKILL.md                     # 给 AI 阅读的检索、自由组合与 QA 指南
├── schemas/                     # JSON Schema 校验定义
│   ├── theme.schema.json
│   ├── component.schema.json
│   └── layout.schema.json
├── themes/                      # 7 套主题配色（含 index.json 与 _template.json）
├── components/                  # 27 个通用构件（含 index.json 与 thumbnails/）
├── layouts/                     # 34 个通用版式（含 index.json 与 thumbnails/）
├── renderer/                    # 渲染引擎、自由组合器、文字预算与自动化 QA
│   ├── engine.py
│   ├── composer.py              # 按 tag 检索与动态跨模板拼装
│   ├── pptx_helpers.py          # Painter 主题感知绘图层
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

## 快速开始

```bash
# 安装依赖（Python 3.10+）
pip install -e ".[dev]"

# 运行全库 Schema 校验、34 版式极限压力与自由组合测试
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

# 1. 按颜色/场景标签检索主题，按能力标签检索构件
themes = search_themes(["红色"])
comps = search_components(["KPI", "优缺点"])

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

## 新增 PPT 入库标准流程

1. **提供素材**：准备完整 PPT 或逐页截图。
2. **产出分析报告**：按 [analysis/TEMPLATE.md](analysis/TEMPLATE.md) 模板输出主题/构件/布局判定，并存档至 `analysis/archive/`。
3. **人工确认去重**：复核“建议复用”条目，优先扩展参数而非重复新建相似构件/版式。
4. **生成 JSON**：按分析报告中的指令生成对应 `themes/`、`components/`、`layouts/` JSON 文件（严禁具体内容与硬编码色值）。
5. **本地校验三连**：Schema 校验 → 正常/极限内容渲染 → 自动化 QA（防溢出、防越界、防硬编码色值）与原图比对。
6. **提交入库**：更新各层 `index.json` 与 `CHANGELOG.md` 后提交。

## 路线图

- [x] **阶段一（MVP 验证）**：搭建仓库骨架，跑通首批版式的全链路（数据 → 渲染 → 测试）。
- [x] **阶段二（打标与预算）**：完善三层 `tags` 检索体系、领域通用化与 `text_budget` 校准。
- [x] **阶段三（批量沉淀与自由组合）**：沉淀 7 套主题、27 个正交构件、34 个通用版式，上线 `composer` 跨模板自由拼装引擎。
- [ ] **阶段四（持续迭代）**：持续喂入不同风格 PPT 与图表类型，按标准六步循环扩展并优化去重。
