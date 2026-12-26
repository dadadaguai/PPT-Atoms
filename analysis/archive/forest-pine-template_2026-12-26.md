# 分析报告：松林墨绿工程结题模板（20页） · 2026-12-26

> 说明：仅提炼视觉主题、通用构件与版式几何，不含原 PPT 业务内容与标题。

## A. 主题判定
- 新建 `forest-pine`（`themes/forest-pine.json`）：主色 `#005826`、次色 `#2E7D32`、浅底 `#ECF4EE`、高亮金 `#FFC000`、警示红 `#C00000`。

## B. 构件与版式判定（优先复用既有 `C01`–`C20`）
- **复用**：`C05_section_header`（`variant="full_bar"`）、`C06_lead_banner`、`C08_tag_conclusion_bar`、`C10_comparison_table`（考核对比表与预算表）、`C15_numbered_callout_list`（第 18 页全幅分点结论）。
- **新增正交构件**：`C21_timeline_milestones`（多阶段配图时间轴+底标卡）、`C22_arrow_pair_rows`（左右箭头映射行）、`C23_exhibit_wall`（多宫格成果/证书画廊墙）。
- **新增版式**：`L24_timeline_and_kpis`、`L25_full_table_and_summary`、`L26_numbered_rows_full`、`L27_arrow_pair_matrix`、`L28_exhibit_wall`。

## C. 校验与对比结果
- `examples/demo_p2_content.json` -> `examples/demo_p2.pptx`（5 页）全部通过 `QAReport` 与 `pytest -v`（11 passed，覆盖全库 28 个版式正常与极限压力测试）。
