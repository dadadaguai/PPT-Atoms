# 分析报告：科技钴蓝系统架构模板（17页） · 2026-12-26

> 说明：仅提炼视觉主题、通用构件与版式几何，不含原 PPT 业务内容与标题。

## A. 主题判定
- 新建 `cobalt-tech`（`themes/cobalt-tech.json`）：主色 `#004AAD`、次色 `#0070C0`、浅蓝 `#89C4EB`、浅冰蓝底 `#E5F2F9`、浅底 `#F3FAFC`。

## B. 构件与版式判定（优先复用既有 `C01`–`C25`）
- **复用**：`C05_section_header`、`C06_lead_banner`、`C07_panel_card`、`C10_comparison_table`、`C13_step_flow`（`orientation="vertical"`，第 8 页左列流水线）、`C22_arrow_pair_rows`（第 16 页问题->对策行）。
- **新增正交构件**：`C26_io_architecture`（输入-核心模块-输出系统架构图）、`C27_chevron_banner_steps`（横向箭头递进步骤横幅条）。
- **新增版式**：`L32_io_architecture_page`、`L33_pipeline_and_data_split`、`L34_chevron_steps_and_split`。

## C. 校验与对比结果
- `examples/demo_p4_content.json` -> `examples/demo_p4.pptx`（3 页）零警告通过 `QAReport` 与 `pytest -v`（11 passed，覆盖全库 34 个版式正常与极限压力测试）。
