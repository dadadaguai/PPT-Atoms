# 分析报告：翠绿高密度汇报模板（17页） · 2026-12-26

> 说明：仅提炼视觉主题、通用构件与版式几何，不含原 PPT 业务内容与标题。

## A. 主题判定
- 新建 `emerald-green`（`themes/emerald-green.json`）：主色 `#11754F`、次色 `#029676`、浅底 `#EAF4EF`、高亮黄 `#FECC16`、警示红 `#C00000`。

## B. 构件与版式判定（优先复用既有 `C01`–`C19`）
- **复用并扩展**：`C05_section_header` 新增 `variant="full_bar"` 支持全宽色条页眉；复用 `C06_lead_banner`、`C07_panel_card`、`C13_step_flow`、`L02_toc_sidebar`、`L13_banner_cover_title`。
- **新增构件**：`C20_kpi_grid`（2×2 / N列大数字关键指标网格卡）。
- **新增版式**：`L21_three_column_cards`（三栏等宽卡片）、`L22_two_by_two_cards`（四象限 2×2 卡片）、`L23_kpi_and_media_showcase`（大数字指标网格 + 图文对比 + 底部步骤条）。

## C. 校验与对比结果
- 通用示例 `examples/demo_p1_content.json` -> `examples/demo_p1.pptx`（5 页）全部通过 `QAReport` 与 `pytest -v`（11 passed）。
