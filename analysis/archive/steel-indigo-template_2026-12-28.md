# 分析报告：钢青红撞色研发汇报模板（37页） · 2026-12-28

> 说明：仅提炼视觉主题、通用构件与版式几何，不含原 PPT 业务内容与标题。

## A. 主题判定
- 新建 `steel-indigo`（`themes/steel-indigo.json`）：主色 `#31589D`、次色 `#1C468A`、浅底 `#EDF2FA`、红蓝撞色警示 `#8F1111`、深蓝 `#00377A`。

## B. 构件与版式判定（优先复用既有 `C01`–`C27`）
- **复用并扩展**：`C07_panel_card` 新增 `header_style="warn_solid"` 支持红蓝撞色列头；复用 `C05_section_header`、`C10_comparison_table`、`C12_badge_rows`。
- **新增正交构件**：`C28_section_divider`（章节过渡分隔主视觉）、`C29_hub_four_quadrants`（中心圆核四向辐射布局组）、`C30_gantt_bar_table`（表格化横向进度条甘特表）、`C31_vertical_timeline`（纵向节点里程碑时间轴）。
- **新增版式**：`L35_section_divider`、`L36_four_column_pillars`、`L37_hub_four_quadrants`、`L38_gantt_bar_table`、`L39_vertical_timeline`。

## C. 校验与对比结果
- `examples/demo_pA_content.json` -> `examples/demo_pA.pptx`（5 页）全部通过 `QAReport` 与 `pytest -v`（11 passed，覆盖全库 39 个版式）。
