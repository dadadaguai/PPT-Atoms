# PPT-Atoms — AI 使用与协作指南（SKILL）

本文件面向下游 AI（内容生成者 / JSON 生成者），说明如何按标签检索主题、构件与版式，如何在已有版式与**跨模板自由组合**之间选择，以及如何运行本地 QA。

## 1. 核心约束（红线）

1. **严格分层**：
   - `themes/*.json`：存放具体十六进制色值、字体名称与字号、画布与内容区尺寸，以及色系/风格 `tags`。
   - `components/*.json`：**禁止出现具体十六进制色值（如 `#AB1E21`）和具体英寸数**，颜色必须使用 `theme.colors.*` 或颜色键名引用。
   - `layouts/*.json`：`regions` 中的 `{x, y, w, h}` 必须全部为 `0` 到 `1` 之间的相对比例（相对内容区），不包含具体色值、英寸数和具体业务文字。
2. **先检索后新建**：
   - 在建议或创建新构件/新布局前，必须先读取 `components/index.json` 和 `layouts/index.json`，比对相近 `tags`。
   - 仅当结构性差异明显（`slots` 或 `regions` 根本不同）时才新建 ID；否则优先复用或扩展可选参数（`params`）。
3. **禁止绕过校验**：
   - 所有新增/修改的 JSON 文件必须通过 `schemas/*.schema.json` 校验。
   - 渲染内容 JSON 必须符合目标 layout 的 `content_schema`。

## 2. 按标签检索（主题 / 构件 / 版式）

不要一次性读取全部 JSON 文件，使用 `renderer.composer` 按 `tags` 筛选：

```python
from renderer import search_themes, search_components, search_layouts

# 按颜色/场景标签检索主题
themes = search_themes(["蓝色", "科研"], match_all=True)

# 按能力标签检索构件
comps = search_components(["甘特图", "大括号", "矩阵"])

# 按场景标签检索已有版式
layouts = search_layouts(["技术路线"])
```

## 3. 两种出图方式：复用已有版式 vs 自由组合新版式

### 方式 A：直接复用已有版式（任意主题可自由切换）

```python
from renderer import render_page, render_deck

result = render_page(
    theme_id="red-annual-report",  # 可随时替换为 blue-academic / azure-horizon
    layout_id="L16_roadmap_matrix",
    content={...},
    out_path="examples/out.pptx",
)
```

### 方式 B：按标签跨模板自由组合全新版式（`compose_layout_spec`）

当已有 20 个版式不完全匹配需求时，可将任意构件按网格行/列自由拼装成全新 `layout_spec`（会自动通过 `layout.schema.json` 校验与 `QAReport` 检测）：

```python
from renderer import compose_layout_spec, compose_page

spec = compose_layout_spec(
    layout_id="L98_hybrid_custom",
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

result = compose_page("azure-horizon", spec, content={...}, out_path="examples/hybrid.pptx")
```

## 4. 本地校验与 QA

执行测试套件以运行 Schema 校验、零硬编码色值审计、索引一致性及全版式极限长度渲染 QA：

```bash
pytest -v
```
