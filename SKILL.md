# PPT-Atoms — AI 使用与协作指南（SKILL）

本文件面向下游 AI（内容生成者 / JSON 生成者），说明如何检索仓库、按 Schema 生成文件与内容，以及如何执行本地 QA。

## 1. 核心约束（红线）

1. **严格分层**：
   - `themes/*.json`：存放具体十六进制色值、字体名称与字号、画布与内容区尺寸。
   - `components/*.json`：**禁止出现具体十六进制色值（如 `#AB1E21`）和具体英寸数**，颜色必须使用 `theme.colors.*` 等变量引用。
   - `layouts/*.json`：`regions` 中的 `{x, y, w, h}` 必须全部为 `0` 到 `1` 之间的相对比例（相对内容区），不包含具体色值、英寸数和具体业务文字。
2. **先检索后新建**：
   - 在建议或创建新构件/新布局前，必须先读取 `components/index.json` 和 `layouts/index.json`，比对相近 `tags`。
   - 仅当结构性差异明显（`slots` 或 `regions` 根本不同）时才新建 ID；否则优先复用或扩展可选参数。
3. **禁止绕过校验**：
   - 所有新增/修改的 JSON 文件必须通过 `schemas/*.schema.json` 校验。
   - 渲染内容 JSON 必须符合目标 layout 的 `content_schema`。

## 2. 按场景检索版式

不要一次性读取所有 `layouts/*.json`：

1. 先读取 `layouts/index.json`，按场景 `tags`（如 `趋势`、`对比`、`流程`、`卡片`、`成效展示`）筛选候选版式 ID。
2. 再读取候选的 `layouts/<layout_id>.json`，查看其 `content_schema`、`min_items` / `max_items` 和 `components_used`。
3. 如需确认文字长度上限，按 `components_used` 读取对应 `components/<component_id>.json` 的 `text_budget`。

## 3. 生成内容并调用渲染器

渲染引擎固定入口（见 `renderer/engine.py`）：

```python
from renderer.engine import render_page, render_deck

result = render_page(
    theme_id="red-annual-report",
    layout_id="L01_three_card",
    content={...},
    out_path="examples/demo.pptx",
)
```

调用前引擎会自动用 `layout.content_schema` 校验 `content`；结构不匹配会直接报错退出。

## 4. 本地校验与 QA

执行测试套件以运行 Schema 校验与版式 QA：

```bash
pytest
```

QA 检测覆盖：
- Schema 结构合法性与 `schema_version` 检查；
- 正常长度 + 极限长度（`text_budget.max_chars`）渲染检测；
- 元素越界检测、非合法重叠检测、主题色值抽样审计。

## 5. 入库清单（Definition of Done）

每次基于新 PPT 扩充仓库时，确保完成：
- [ ] 分析报告已按 `analysis/TEMPLATE.md` 存档至 `analysis/archive/`
- [ ] 报告中已写明与已有构件/版式的去重比对结果
- [ ] 新增 JSON 全部通过 `jsonschema` 校验
- [ ] 正常长度与极限长度渲染测试通过，无越界/异常重叠/硬编码色值
- [ ] `themes/index.json`、`components/index.json`、`layouts/index.json` 已更新
- [ ] `CHANGELOG.md` 已追加记录
