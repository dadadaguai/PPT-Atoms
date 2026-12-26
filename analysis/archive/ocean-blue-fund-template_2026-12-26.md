# 分析报告：基金生态青蓝汇报模板（18页） · 2026-12-26

> 说明：本报告仅提炼模板的视觉主题、通用构件结构与版式几何骨架，不包含原 PPT 中的任何具体课题、区域名称或业务文本内容。

## A. 主题判定
- 建议：新建主题 `azure-horizon`（`themes/azure-horizon.json`），色系偏向明快青蓝（含亮天蓝 `mid=#2E75B6` / `light=#9DC3E6` 及金色高亮 `highlight_on_dark=#FFC000`），与 `blue-academic` 形成深蓝庄重 vs 青蓝现代双学术分支。
- 同步补充：在 `themes/index.json` 新增 `tags` 字段，并新增 `red-annual-report`（中国红主题）用于跨色系验证。
- 画布与内容区实测（英寸）：`canvas={w_in: 13.333, h_in: 7.5}`，`content_area={x0: 0.53, y0: 0.18, x1: 12.80, y1: 7.05}`。
- 置信度：高。

## B. 构件判定（已比对 `components/index.json` 既有 `C01`–`C13`，优先复用与参数扩展）

### 复用并参数扩展的已有构件
- `C03_toc_sidebar` + `C04_toc_list`（第 2、5、11、13、16 页）：复用已有目录体系，通过 `variant="clean"` 与 `zero_pad=true` 支持 `01..05` 数字样式，未新建重复构件。
- `C05_section_header`（全部内容页）：新增 `variant="open_numeral"` 参数支持无底框大号编号页眉，未新建重复构件。
- `C06_lead_banner`（第 3、6、7、8、9、10、12、15、17 页）：新增 `banner_style="solid"` 支持实色通栏导语条，未新建重复构件。
- `C07_panel_card`（第 3、6、9、12、15、17 页）：新增 `header_style="corner_tab"` 与 `media_layout="column"`，覆盖角标卡片与三连竖图列，未新建重复构件。
- `C09_brace_tree`（第 12 页右下）与 `C10_comparison_table`（第 17 页左）：直接复用。

### 新增正交构件（6 个）
- `C14_banner_cover_hero`（第 1、18 页）：全宽横向渐变横幅封面主视觉（结构异于 `C01_cover_hero`）。
- `C15_numbered_callout_list`（第 3 页）：`01/02` 序号徽章分点列表卡。
- `C16_roadmap_matrix`（第 10 页）：行标签（问题/思路/技术）× 多柱技术路线矩阵。
- `C17_gantt_timeline`（第 14 页左）：季度分组 × 月份头 × 错落任务条甘特图。
- `C18_progress_cards`（第 14 页右）：里程碑配图与原生环形进度条（`%`）卡组。
- `C19_grid_cards`（第 15 页右）：分栏色头 + 多行圆角小卡指标矩阵。

## C. 布局判定（已比对 `layouts/index.json` 既有 `L01`–`L12`）
- 复用已有：`L02_toc_sidebar`（第 2、5、11、13、16 页）、`L06_table_left_figure_right`（第 17 页同类表格对比结构）。
- 新增版式（8 个）：`L13_banner_cover_title`（第 1、18 页）、`L14_numbered_list_and_split`（第 3 页）、`L15_two_case_cards`（第 9 页）、`L16_roadmap_matrix`（第 10 页）、`L17_tabbed_points_and_split`（第 12 页）、`L18_gantt_and_progress`（第 14 页）、`L19_figure_left_grid_right`（第 15 页）、`L20_vertical_media_and_flow`（第 6 页）。

## D. 自由组合与跨主题验证结果
- 新增 `renderer/composer.py`，提供基于 `tags` 的三层检索（`search_themes` / `search_components` / `search_layouts`）与动态网格拼装引擎（`compose_layout_spec` / `compose_page` / `compose_deck`）。
- 验证生成 `examples/demo_ocean.pptx`（10 页全覆盖）及跨模板自由组合红版示例 `examples/demo_remix.pptx`（5 页，含 `C09_brace_tree + C18_progress_cards + C08_tag_conclusion_bar` 与 `C17_gantt_timeline + C12_badge_rows` 两种全新混搭版式），`pytest -v` 全部 11 项测试通过。
