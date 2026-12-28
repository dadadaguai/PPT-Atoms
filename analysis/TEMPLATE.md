# 分析报告：<PPT文件名> · <YYYY-MM-DD>

## A. 主题判定
- 建议：新建主题 `<id>` / 复用已有主题 `<已有id>`
- 色值清单（若新建）：
  - `main`: `#......`
  - `mid`: `#......`
  - `light`: `#......`
  - `bg_tint`: `#......`
  - `warn`: `#......`
  - `deep`: `#......`
  - `text_dark`: `#......`
  - `text_mid`: `#......`
  - `surface_light`: `#......`
  - `white`: `#FFFFFF`
- 字体：`<字体名>`
- 画布与内容区实测（英寸）：`canvas={w_in: 13.333, h_in: 7.5}`，`content_area={x0: ..., y0: ..., x1: ..., y1: ...}`
- 置信度：高 / 中 / 低（低置信度的色值注明“目测估算，建议用取色工具复核”）

## B. 构件判定（每个识别出的构件一条）
### 候选构件 1
- 来源：第 N 页，`<截图文件名或页面描述>`
- 建议：新建 `C_xx_<名称>` / 复用已有 `C_xx`（相似度：高 / 中，若非新建到此为止）
- tags（仅使用受控小写英文 slug，如 `cards`/`table`/`matrix`/`comparison`/`pros-cons`/`timeline`/`gantt`/`lifecycle`/`roadmap`/`flow`/`funnel`/`architecture`/`tree`/`pyramid`/`concentric`/`venn`/`quadrants`/`mindmap`/`kpi`/`progress`/`list`/`media`/`report`）：`[...]`
- slots：`[...]`
- slot_schema（单点真源，约束内部字段结构）：`{...}`
- params（相对值，不写死色值）：`{...}`
- text_budget 建议：每行约 N 字，最大 M 字，超出策略：`shrink_font` / `truncate_ellipsis` / `wrap_more_lines`
- 与已有构件的相似性检查：已比对 `components/index.json`，是否与 `C_xx` 高度相似？是否建议人工确认去重？

## C. 布局判定（每页一条）
### 候选布局 1
- 来源：第 N 页
- 建议：新建 `L_xx_<名称>` / 复用已有 `L_xx`
- tags（受控小写英文 slug）：`[...]`
- regions（0–1 比例坐标，列出每个区域）：`{...}`
- components_used：`[...]`
- content_schema 草图：列出所需顶层区域键名与必填约束（内部槽位优先复用构件 `slot_schema`）
- 与已有布局的相似性检查：已比对 `layouts/index.json`，确认非重复 / 建议扩展已有布局参数

> 入库前统一运行 `ppt-atoms sync-index` 与 `pytest -v` 校验索引同步与全量 QA。

## D. 不确定 / 需要人工确认的点
- 列出把握不准的地方（例如色值是渐变还是纯色、某构件是否应拆分为更小构件、是否与已有条目合并等）

## E. 给下游 AI 的生成指令
> 请按 `schemas/theme.schema.json`、`schemas/component.schema.json`、`schemas/layout.schema.json` 生成以下文件：
> - `themes/<id>.json`（如需新建）
> - `components/<C_xx_name>.json`
> - `layouts/<L_xx_name>.json`
>
> 字段取值严格遵循上述 A/B/C 节定义，禁止在 component 与 layout 中写入十六进制色值或绝对英寸数。

## F. 测试用假内容建议
- **正常长度假内容**：`<JSON 片段>`
- **极限长度假内容**：`<每个字段塞满 text_budget.max_chars 的 JSON 片段>`
