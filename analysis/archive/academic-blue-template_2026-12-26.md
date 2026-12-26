# 分析报告：学术答辩汇报模板（17页） · 2026-12-26

> 说明：本报告仅提炼模板的视觉主题、通用构件结构与版式几何骨架，不包含原 PPT 中的任何具体课题名称、单位名或业务文本内容。

## A. 主题判定
- 建议：新建主题 `blue-academic`（`themes/blue-academic.json`）
- 色值清单：
  - `main`: `#0046A5`（主学术蓝，对应原模板 `accent1`）
  - `mid`: `#0B4FA1`（次级深蓝，用于封面徽章与渐变过渡）
  - `light`: `#8FB0DC`（浅蓝，用于连接箭头与浅框线）
  - `bg_tint`: `#E6EDF6`（浅蓝底色，`accent1` 10% 透明叠加白底）
  - `warn`: `#C00000`（高亮强调红，用于核心词与标注框强调）
  - `deep`: `#002F73`（深海蓝，用于封面底栏渐变深端）
  - `text_dark`: `#1A1A1A`
  - `text_mid`: `#6B7280`
  - `surface_light`: `#F5F6F8`
  - `white`: `#FFFFFF`
  - `highlight_on_dark`: `#FFFF00`（深蓝底色上的亮黄标题字）
  - `border_muted`: `#D9D9D9`
- 字体：`Microsoft YaHei`（数字徽章可选 `Arial Black`）
- 画布与内容区实测（英寸）：`canvas={w_in: 13.333, h_in: 7.5}`，`content_area={x0: 0.53, y0: 0.18, x1: 12.80, y1: 7.05}`
- 置信度：高（全部色值与坐标均从 PPTX XML 直接实测提取）

## B. 构件判定（已比对 `components/index.json`，仓库原为空，本次新建 13 个正交构件）

| ID | 名称 | 来源页码 | render_fn | slots | 相似性/去重结论 |
| --- | --- | --- | --- | --- | --- |
| `C01_cover_hero` | 学术封面主视觉区 | 第 1、17 页 | `cover_hero` | `kicker, title, subtitle, role_badge, event_tag, authors` | 新建；封面与致谢页共用 |
| `C02_affiliation_footer` | 底部多单位信息栏 | 第 1、17 页 | `affiliation_footer` | `affiliations` | 新建；支持 1–5 栏自适应分割线 |
| `C03_toc_sidebar` | 左侧切角目录竖栏 | 第 2、8、14 页 | `toc_sidebar` | `title, subtitle_en` | 新建 |
| `C04_toc_list` | 编号胶囊目录列表 | 第 2、8、14 页 | `toc_list` | `items, active_index` | 新建 |
| `C05_section_header` | 章节页眉与底边条 | 第 3–7、9–13、15–16 页 | `section_header` | `badge, title` | 新建；12 页内页统一复用 |
| `C06_lead_banner` | 核心导语横幅卡片 | 第 3–7、9–12、16 页 | `lead_banner` | `points` | 新建；支持 `{{warn}}` 与 `[[main]]` 高亮标记 |
| `C07_panel_card` | 多功能图文面板卡片 | 第 3–7、9–13、15–16 页 | `panel_card` | `header, media, points, callout, footer_note` | 新建；通过 `region.params` 参数化替代 5+ 相似卡片，避免构件膨胀 |
| `C08_tag_conclusion_bar` | 底部标签结论横条 | 第 3、6 页 | `tag_conclusion_bar` | `tag, text` | 新建 |
| `C09_brace_tree` | 大括号分解树形构件 | 第 4 页 | `brace_tree` | `root, branches, media` | 新建 |
| `C10_comparison_table` | 学术参数对比表格 | 第 6 页 | `comparison_table` | `headers, rows` | 新建 |
| `C11_pill_stack` | 纵向要点胶囊与深色总结块 | 第 15 页 | `pill_stack` | `pills, highlight_box` | 新建 |
| `C12_badge_rows` | 徽章标签与说明行列表 | 第 16 页 | `badge_rows` | `rows` | 新建 |
| `C13_step_flow` | 箭头步骤流程链 | 第 9、10、12 页 | `step_flow` | `steps` | 新建；`orientation` 统一支持横向与纵向 |

## C. 布局判定（已比对 `layouts/index.json`，本次合并同类页并沉淀 12 个通用版式）

- `L01_cover_title`（第 1、17 页）：`C01_cover_hero` + `C02_affiliation_footer`
- `L02_toc_sidebar`（第 2、8、14 页）：`C03_toc_sidebar` + `C04_toc_list`
- `L03_dual_panel_conclusion`（第 3 页）：`header` + `lead` + `left_panel` + `right_panel` + `conclusion`
- `L04_brace_tree_and_split`（第 4 页）：`header` + `lead` + `left_tree` + `right_top` + `right_bottom_left` + `right_bottom_right` + `bottom_points`
- `L05_wide_left_narrow_right`（第 5 页）：`header` + `lead` + `left_panel` + `right_panel`
- `L06_table_left_figure_right`（第 6 页）：`header` + `lead` + `left_table` + `right_panel` + `conclusion`
- `L07_narrow_left_wide_right`（第 7、11 页）：`header` + `lead` + `left_panel` + `right_panel`
- `L08_figure_left_cards_steps_right`（第 9、10 页）：`header` + `lead` + `left_panel` + `right_top_card` + `right_mid_card` + `right_steps`
- `L09_gallery_and_vertical_flow`（第 12 页）：`header` + `lead` + `left_figures` + `left_flow` + `right_figure` + `right_steps`
- `L10_pills_left_gallery_right`（第 15 页）：`header` + `left_pills` + `right_gallery`
- `L11_media_row_and_badge_list`（第 16 页）：`header` + `lead` + `media_row` + `badge_list`
- `L12_tall_media_and_callouts`（第 13 页）：`header` + `left_tall_media` + `right_headline` + `right_media` + `bottom_left_callout` + `bottom_right_callout`

## D. 不确定 / 人工确认点与处理说明
- 原模板中的多页高相似卡片（实色顶栏/浅底顶栏/下箭头/实色底条）已统一收口到 `C07_panel_card`，通过 `layout.regions.<name>.params` 注入样式变体，未重复新建构件 ID。
- 原模板使用的思源系列字体在本机未安装，已在 `themes/blue-academic.json` 中映射为跨平台稳定可用的 `Microsoft YaHei` + `Arial Black`。

## E. 验证与对比结果
- 使用纯通用占位示例内容 `examples/demo_content.json`（不含原 PPT 任何业务标题或图片）渲染生成 `examples/demo_academic.pptx`（13 页，覆盖全部 12 个版式）。
- `pytest -v` 全部 9 项测试通过（Schema 校验、零硬编码色值校验、注册表一致性、正常长度及极限长度压力渲染 QA）。
- 通过 PowerPoint 导出 PNG 与原模板 17 页逐一视觉比对，版式结构、比例网格、层级关系与色彩对比度均一致可用。
