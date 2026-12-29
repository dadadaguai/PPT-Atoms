# Changelog

本文件记录 PPT-Atoms 仓库的所有重要变更（遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 约定）。

每次基于新 PPT 分析并入库时，需追加一条记录，注明日期、来源 PPT、以及新增或复用的 Theme / Component / Layout ID；若 `schemas/*.schema.json` 发生结构性升级，需同时写明 `schema_version` 变更及迁移说明。

---

## [0.15.0] - 2026-12-29

### Added
- **`.pptx` 与 `.xlsx` 图片及原生图表提取（`renderer/ooxml_charts.py`、`renderer/media_extractor.py`）**：
  - `extract_pptx_media`：按真实幻灯片顺序提取 `.pptx` 内嵌图片（自动过滤在多页重复出现的母版水印/背景图）与原生 DrawingML 图表（`ppt/charts/chart*.xml`），附带页码、页标题、正文上下文与结构化 `chart_data`。
  - `extract_xlsx_media`：按工作表顺序提取 `.xlsx` 内嵌图片与原生 Excel 图表（`xl/charts/chart*.xml`），同时支持缓存值与公式引用区间（如 `Sheet1!$B$2:$B$6`）自动解析。
  - 新增零外部二进制依赖的 `ooxml_charts.py` 渲染器，可将柱状图、条形图、折线图、面积图、散点图、饼图与环形图渲染为高清中文 PNG 预览，并在 `media_manifest.json` 保留原始 `chart_data` 供上层 AI 按主题色重绘或复核。
  - 在 `tests/test_layouts.py` 新增 `test_extract_media_pptx_and_xlsx_charts` 端到端测试覆盖重复水印过滤、PPTX 原生图表与无缓存 openpyxl Excel 柱图/饼图提取。
- **双轨多模态协同提取协议（`SKILL.md`）**：
  - 明确将提取主动权优先交给上层 AI（**Track A**：充分利用上层 AI 原生多模态识图、页面视觉理解、自由裁剪与按主题重绘图表能力，避免确定性脚本限制 AI 能力上限），同时以 `ppt-atoms extract-media` 作为 **Track B** 确定性全量保底与交叉印证基线，双轨对照后择优采用。

---

## [0.14.0] - 2026-12-29

### Added
- **图文资产提取与语义关联流水线（`renderer/media_extractor.py`、`ppt-atoms extract-media`）**：
  - 支持从 `.docx`（纯标准库解析读取顺序、章节标题、前后文与图注，自动过滤误判的下一节标题）、学术论文 `.pdf`（双栏隔离、NFKC 全角图号兼容、中英双语图注合并、矢量图与嵌入式大图精准裁剪，自动过滤刊头与作者简介头像）及本地图片目录批量提取插图，输出结构化 `media_manifest.json`（含尺寸、长宽比、推荐槽位 `wide_panel`/`tall_panel`/`gallery_tile` 及可选 `--ocr` 缩放加速文本）。
  - 在 `SKILL.md` 升级为 6 步图文优先工作流：先提取图库与上下文、结合文件名/图注与视觉或 OCR 理解匹配图表语义与长宽比，再落入预设图文版式或纯 JSON `"compose"` 自定义图文面板，杜绝带图文档/论文“丢图”问题。
  - 在 `pyproject.toml` 增加可选扩展依赖 `media`（`pymupdf`）与 `ocr`（`rapidocr-onnxruntime`），并在 `renderer/__init__.py` 导出媒体提取 API。

### Fixed
- **默认原比例完整贴图（`fit="contain"`）**：修复 `Painter.picture` 过去默认中心裁剪导致图表坐标轴、图例与流程图边缘被裁切的问题；改为默认 `fit="contain"` 居中完整呈现并自动转换非原生格式，仍支持按需显式指定 `fit="cover"`。

---

## [0.13.0] - 2026-12-28

### Added
- **声明式自由组合（`deck.json` `"compose"`）**：`render_deck` 原生支持在纯 JSON 页面中编写 `"compose"` 块直接拼装任意构件行列，无需写 Python 脚本。
- **受控英文 Tag 词表与索引同步**：全库 9 套主题、37 个构件、45 个版式统一迁移为规范小写英文 slug 标签；`composer.py` 内置 `TAG_ALIASES` 兼容中文别名检索；新增 `ppt-atoms sync-index` 与严格 `name`/`tags` 一致性测试。
- **打包与技能分发增强**：新增 `ppt-atoms pack-skill` 一键打包精简根级 `SKILL.md` `.zip`（约 130 KB），并在 `pyproject.toml` + `engine.py` 补齐非 editable wheel 安装的数据目录解析。
- **组件级 `slot_schema` 单点校验**：在 `schemas/component.schema.json` 支持可选 `slot_schema`，为 13 个高频多字段构件补充内部槽位结构校验，在渲染前精准报错拦截非法字段。
- **剩余组件同组字号同步与同排 `panel_card` 跨区域字号审计**：补全 `pill_stack`、`step_flow`、`hub_four_quadrants`、`funnel_conversion`、`hub_mindmap`、`grid_cards` 组字号同步，并在 `qa.py` 新增同排兄弟卡片字号漂移检测。

---

## [0.12.2] - 2026-12-28

### Added
- **目录页总览模式与章节过渡页成对校验**：
  - `L02_toc_sidebar` / `C04_toc_list` 新增 `active_index: -1` 总目录模式（所有章节圆标与文字均等清晰显示），避免紧凑汇报在仅有首页目录时被迫单亮第一章、置灰后续章节。
  - 在 `run_deck_qa` 新增 `navigation_warnings` 审计及 `SKILL.md` 目录与章节过渡成对规范：当多章汇报仅在开头高亮第一章（`active_index=0`）而后续缺少第二/三章过渡页（`active_index=1, 2...` 或 `L35_section_divider`）时，自动提示补齐过渡页或切换 `active_index=-1`。

---

## [0.12.1] - 2026-12-28

### Fixed
- 基于 7 类真实业务/学习/架构/项目材料（7 套主题 × 30 页混合预设与自由组合）实测反哺的 6 项原子修复：
  - `fix(logic_charts)`：为 `Painter.line` 增加可选 `background` 参数并将 `C33_concentric_rings` 辐射连线置底，修复 5 节点等奇数场景下的连线与卡片重叠问题。
  - `fix(cover)`：`C01_cover_hero` 的 `role_badge` / `event_tag` 改为按视觉字符宽度动态居中伸缩，消除长副标签尴尬断词换行。
  - `fix(kpi_and_timeline)`：`C24_pros_cons_split` 在自由组合窄栏（`< 4.2"`）下自动切换为纵向顶标题卡片；`C20_kpi_grid` 数字与标签垂直居中紧凑排布。
  - `fix(gantt_bar_table)`：`C30_gantt_bar_table` 支持自定义 `index_header` / `content_header` / `owner_header`，去除写死的学术表头文案并同步时间列表头字号。
  - `feat(cli)`：`ppt-atoms catalog` 与 `search --kind layouts` 直接输出 `required_keys`，降低下游 AI 填槽字段名试错成本。
  - `fix(diagrams)`：`C09_brace_tree` 接入同组分支字号同步。

---

## [0.12.0] - 2026-12-28

### Added
- **同组字号同步与 12–32pt 汇报可读性规范（`renderer/pptx_helpers.py`、`renderer/qa.py`）**：
  - 在 `Painter` 新增 `uniform_font_size(...)` 与 `TextRecord` / `RegionRecord` 遥测，统一 `toc_list`、`badge_rows`、`numbered_callout_list`、`kpi_grid`、`timeline_milestones`、`arrow_pair_rows`、`pros_cons_split`、`chronicle_columns`、`chevron_banner_steps`、`gantt_bar_table`、`vertical_timeline`、`pyramid_layers`、`concentric_rings`、`lifecycle_stages` 等组件内同级兄弟元素的落盘字号，根治目录页与多栏卡片“一行大字一行小字”问题。
  - 在 `qa.py` 新增内容字号区间检查（正文 12–32pt、同组字号差 `<= 1.5pt`）、大框空洞/头重脚轻检测（`< 22%` 警告、`< 15%` 严控）、兄弟列密度失衡检测（`>= 2.5x`）、假图占位泄漏检测，以及跨页 `run_deck_qa` 整套审计。
- **整套页眉样式自动统一与比例护栏（`renderer/engine.py`、`renderer/composer.py`）**：
  - `render_deck` / `compose_deck` 新增可选 `deck_style`（默认 `header_variant="auto"`，兼容任意主题的 `defaults.header_variant` 或自动对齐首张正文页样式，支持 `per_slide` 关闭），杜绝跨版式混搭导致页眉风格乱跳且绝不锁死单一主题。
  - `compose_layout_spec` 新增行列权重比例护栏，防止同排多框出现极端瘦长/巨宽失衡。
- **面向下游 AI 的 CLI 效率升级（`renderer/__main__.py`）**：
  - 新增 `ppt-atoms catalog [--no-media]` 一键紧凑总览与无图版式过滤（`layout_has_media_slot`）。
  - `search --all` 命中 0 条时自动附带 `fallback_or_matches`；`inspect` 自动附带来自 `examples/` 的可运行 `example_payload`；`render --strict` 输出完整 `deck_qa` 并接入最终自检阻断门禁。

---

## [0.11.0] - 2026-12-28

### Changed
- **基于真实生成 15 页演示稿的视觉缺陷反哺与规则升级**：
  - 修复 `cover_and_toc.py` 中 `toc_list` 胶囊高度略大于圆标导致的左端边线毛刺，以及 `toc_sidebar` 竖排英文副标题过窄换行的挤压问题。
  - 优化 `panels.py`：
    - `panel_card` 正文列表默认顶部对齐（`points_anchor="top"`），消除高卡片内要点悬浮居中导致上下大面积留白；有列表时收紧 `callout` 占比避免底部出现巨大空框。
    - `_draw_media_slot` 在未传图片路径但传入长段正文时自动转为实线浅底摘要卡并采用深色正文字号，仅在短占位文案时保留虚线框。
    - `badge_rows` 取消 `0.48"` 僵硬行高上限，按可用高度均匀铺开行区、自动收窄数字序号标签并添加细腻行间分割线，彻底解决大白卡内 11pt 小字挤压和巨大行间留白。
  - 微调 `chrome.py` 与 `C08_tag_conclusion_bar.json` / `C12_badge_rows.json` 字号与行宽预算，减少底部结论条尾字单字换行。
  - 在 `SKILL.md` 新增全套页眉风格统一、无实图禁用带图占位构件、栏宽/结论条字数防孤行与高密度排版约束。

---

## [0.10.0] - 2026-12-28

### Added
- **通用 Agent Skill 标准化与跨目录 CLI (`ppt-atoms`)**：
  - 为根目录 `SKILL.md` 补充通用 Agent Skills YAML Frontmatter（`name: ppt-atoms`、`description`），支持通过 `npx skills add` 或直接 `git clone` 到 `.agents/skills/`、`~/.claude/skills/`、`~/.codex/skills/` 等目录，在 Claude Code、Codex、Antigravity、Cursor、Trae、CodeBuddy、Qoder、OpenCode、Pi 等工具间即插即用。
  - 新增 `renderer/__main__.py`（并在 `pyproject.toml` 注册 `ppt-atoms` 命令），提供 `search`、`inspect`、`render --strict` 子命令，支持从任意业务项目目录直接检索与渲染输出 `.pptx`。
  - 在 `tests/test_layouts.py` 新增 `test_skill_frontmatter_and_cli_workflow` 校验 `SKILL.md` 头部规范与 CLI 端到端出图。
  - 默认 `README.md` 切换为英文并新增简体中文文档 `README.zh-CN.md`、顶部 Shields.io 图标徽章与通用 Skill 导入指南。

---

## [0.9.0] - 2026-12-28

### Added
- **PPT-B（浅蓝互联网逻辑图表风模板）提炼与入库**：
  - 新增通用商务浅蓝主题 `sky-internet-blue`（`themes/sky-internet-blue.json`）。
  - 新增 6 个高复用逻辑图谱构件：`C32_pyramid_layers`、`C33_concentric_rings`、`C34_venn_intersection`、`C35_lifecycle_stages`、`C36_funnel_conversion`、`C37_hub_mindmap`（`renderer/components/logic_charts.py`）及缩略图。
  - 新增 6 个通用版式：`L40_pyramid_layers_page`、`L41_concentric_rings_page`、`L42_venn_intersection_page`、`L43_lifecycle_stages_page`、`L44_funnel_conversion_page`、`L45_hub_mindmap_page` 及缩略图。
  - 新增通用示例 `examples/demo_pB_content.json`、`examples/demo_pB.pptx` 与分析归档 `analysis/archive/sky-internet-blue-template_2026-12-28.md`。

### Changed
- 扩展 `C05_section_header`（`renderer/components/chrome.py`）支持 `variant="left_bar"`（左侧竖条页眉+副标题样式），并修复同心圆辐射线连接与防重叠边界。

---

## [0.8.0] - 2026-12-28

### Added
- **PPT-A（钢青红撞色研发模板）提炼与入库**：
  - 新增通用配色主题 `steel-indigo`（`themes/steel-indigo.json`）。
  - 新增 4 个正交构件：`C28_section_divider`、`C29_hub_four_quadrants`、`C30_gantt_bar_table`、`C31_vertical_timeline`（`renderer/components/diagrams_extended.py`）及缩略图。
  - 新增 5 个通用版式：`L35_section_divider`、`L36_four_column_pillars`、`L37_hub_four_quadrants`、`L38_gantt_bar_table`、`L39_vertical_timeline` 及缩略图。
  - 新增通用示例 `examples/demo_pA_content.json`、`examples/demo_pA.pptx` 与分析归档 `analysis/archive/steel-indigo-template_2026-12-28.md`。

### Changed
- 扩展 `C07_panel_card` 支持 `header_style="warn_solid"`，实现主色/警示色交替撞色列头。

---

## [0.7.0] - 2026-12-26

### Added
- **PPT-4（科技钴蓝模板）提炼与入库**：
  - 新增通用科技蓝主题 `cobalt-tech`（`themes/cobalt-tech.json`）。
  - 新增 2 个正交构件：`C26_io_architecture`、`C27_chevron_banner_steps`（`renderer/components/kpi_and_timeline.py`）及缩略图。
  - 新增 3 个通用版式：`L32_io_architecture_page`、`L33_pipeline_and_data_split`、`L34_chevron_steps_and_split` 及缩略图。
  - 新增通用示例 `examples/demo_p4_content.json`、`examples/demo_p4.pptx` 与分析归档 `analysis/archive/cobalt-tech-template_2026-12-26.md`。

---

## [0.6.0] - 2026-12-26

### Added
- **PPT-3（海军藏青蓝模板）提炼与入库**：
  - 新增通用藏青蓝主题 `navy-slate`（`themes/navy-slate.json`）。
  - 新增 2 个正交构件：`C24_pros_cons_split`、`C25_chronicle_columns`（`renderer/components/kpi_and_timeline.py`）及缩略图。
  - 新增 3 个通用版式：`L29_pros_cons_showcase`、`L30_chronicle_columns`、`L31_three_pillars_with_banner` 及缩略图。
  - 新增通用示例 `examples/demo_p3_content.json`、`examples/demo_p3.pptx` 与分析归档 `analysis/archive/navy-slate-template_2026-12-26.md`。

---

## [0.5.0] - 2026-12-26

### Added
- **PPT-2（松林墨绿模板）提炼与入库**：
  - 新增通用墨绿主题 `forest-pine`（`themes/forest-pine.json`）。
  - 新增 3 个正交构件：`C21_timeline_milestones`、`C22_arrow_pair_rows`、`C23_exhibit_wall`（`renderer/components/kpi_and_timeline.py`）及缩略图。
  - 新增 5 个通用版式：`L24_timeline_and_kpis`、`L25_full_table_and_summary`、`L26_numbered_rows_full`、`L27_arrow_pair_matrix`、`L28_exhibit_wall` 及缩略图。
  - 新增通用示例 `examples/demo_p2_content.json`、`examples/demo_p2.pptx` 与分析归档 `analysis/archive/forest-pine-template_2026-12-26.md`。

---

## [0.4.0] - 2026-12-26

### Added
- **PPT-1（翠绿高密度模板）提炼与入库**：
  - 新增通用绿色主题 `emerald-green`（`themes/emerald-green.json`）。
  - 新增 `C20_kpi_grid` 大数字关键指标网格卡（`renderer/components/kpi_and_timeline.py`）及缩略图。
  - 新增 3 个通用版式：`L21_three_column_cards`、`L22_two_by_two_cards`、`L23_kpi_and_media_showcase` 及缩略图。
  - 新增通用示例 `examples/demo_p1_content.json`、`examples/demo_p1.pptx` 与分析归档 `analysis/archive/emerald-green-template_2026-12-26.md`。

### Changed
- 扩展 `C05_section_header` 支持 `variant="full_bar"`（全宽实色顶栏页眉）。

---

## [0.3.1] - 2026-12-26

### Changed
- **去领域锁定与通用化改造**：
  - 将 `C01_cover_hero`、`C10_comparison_table`、`C14_banner_cover_hero`、`L01_cover_title`、`L13_banner_cover_title` 及三套主题（`blue-academic` 沉稳深海蓝、`azure-horizon` 现代湖青蓝、`red-annual-report` 正红高亮汇报）的命名、描述与 `tags` 统一泛化为领域无关的高信息密度通用视觉原子，明确支持工作汇报、商业复盘、技术方案、科研答辩等任意场景。
  - 优化 `renderer/composer.py` 的标签检索匹配逻辑（同时匹配 `tags` 与 `name`/`description` 关键字）。
  - 更新 `SKILL.md` 与 `README.md` 协作规范，明确“主题色系与构件/版式完全正交、上层 AI 可跨全库自由调用”。
  - 在 `tests/test_layouts.py` 中新增非学术商业季度复盘（QBR）自由组合渲染验证用例。

---

## [0.3.0] - 2026-12-26

### Added
- **主题库扩展与标签化**：
  - 新增 `azure-horizon`（`themes/azure-horizon.json`，基金生态青蓝）与 `red-annual-report`（`themes/red-annual-report.json`，年终汇报红），为全部主题补充颜色/风格/场景 `tags`。
- **构件库复用增强与新增（`C14`–`C19`）**：
  - 新增 6 个结构正交构件：`C14_banner_cover_hero`、`C15_numbered_callout_list`、`C16_roadmap_matrix`、`C17_gantt_timeline`、`C18_progress_cards`、`C19_grid_cards`，并生成对应缩略图 `components/thumbnails/C14..C19.png`。
- **通用版式库扩展（`L13`–`L20`）**：
  - 新增 8 个通用学术版式：`L13_banner_cover_title` 至 `L20_vertical_media_and_flow`（同时复用 `L02_toc_sidebar` 与 `L06_table_left_figure_right`），生成 `layouts/thumbnails/L13..L20.png`。
- **标签检索与跨模板自由组合引擎**：
  - 新增 `renderer/composer.py`（`search_themes`、`search_components`、`search_layouts`、`compose_layout_spec`、`compose_page`、`compose_deck`），支持按 `tags` 筛选并实时将不同来源构件自由拼装为新样式与跨主题混搭输出。
  - 新增纯通用示例 `examples/demo_ocean_content.json`、`examples/demo_ocean.pptx` 及跨模板混搭红版示例 `examples/demo_remix.pptx`。
  - 新增分析归档 `analysis/archive/ocean-blue-fund-template_2026-12-26.md`。

### Changed
- `schemas/theme.schema.json` 新增可选 `tags` 数组（兼容 `schema_version: 1`）。
- 扩展 `C03_toc_sidebar`（`variant: clean`）、`C04_toc_list`（`zero_pad`）、`C05_section_header`（`variant: open_numeral`）、`C06_lead_banner`（`banner_style: solid`）与 `C07_panel_card`（`header_style: corner_tab`、`media_layout: column`），最大化构件跨 PPT 复用。
- 更新 `SKILL.md` 与 `tests/test_layouts.py`（覆盖 20 个版式正常/极限渲染、标签检索与跨模板自由组合测试）。

---

## [0.2.0] - 2026-12-26

### Added
- **主题库**：
  - 新增 `blue-academic`（`themes/blue-academic.json`）：提取自科研学术答辩汇报模板的学术蓝配色体系（主蓝/次蓝/浅蓝底/强调红/高亮黄）、字体角色映射及 `13.333×7.5` 英寸内容区坐标，并更新 `themes/index.json`。
- **构件库（13 个正交构件）**：
  - 新增 `C01_cover_hero`、`C02_affiliation_footer`、`C03_toc_sidebar`、`C04_toc_list`、`C05_section_header`、`C06_lead_banner`、`C07_panel_card`、`C08_tag_conclusion_bar`、`C09_brace_tree`、`C10_comparison_table`、`C11_pill_stack`、`C12_badge_rows`、`C13_step_flow`，同步更新 `components/index.json`。
- **布局库（12 个通用学术版式）**：
  - 新增 `L01_cover_title` 至 `L12_tall_media_and_callouts`，完整覆盖 17 页汇报模板的封面、目录、双栏对比、大括号分解、参数表格、流程演化、图文展示、效益列表与致谢结束页结构，生成 `layouts/thumbnails/*.png` 并更新 `layouts/index.json`。
- **渲染器与测试增强**：
  - 完善 `renderer/pptx_helpers.py`、`renderer/text_budget.py` 与 `renderer/engine.py`（支持 `Painter` 主题感知绘图、`{{warn}}`/`[[main]]` 内联高亮、自动运行 `QAReport` 与 `region.params` 参数覆写）。
  - 新增构件渲染模块 `renderer/components/{cover_and_toc,chrome,panels,diagrams}.py`。
  - 扩充 `examples/demo_content.json` 与 `examples/demo_academic.pptx`（纯通用占位内容），并在 `tests/test_layouts.py` 中加入零硬编码色值审计、索引一致性校验、全部 12 版式正常长度与极限长度压力测试。
- **分析归档**：
  - 新增 `analysis/archive/academic-blue-template_2026-12-26.md`。

### Changed
- `schemas/theme.schema.json` 新增可选字段 `font.families`（向后兼容 `schema_version: 1`）。
- `schemas/layout.schema.json` 在 `region` 中新增可选 `params` 覆写字段（仍严格禁止十六进制色值）。

---

## [0.1.0] - 2026-12-26

### Added
- **仓库骨架与工程配置**：
  - 初始化三层数据模型目录结构：`themes/`、`components/`（含 `thumbnails/`）、`layouts/`（含 `thumbnails/`）。
  - 新增 `pyproject.toml`、`.gitignore`（忽略本地文档 `MRDandPRD.md` 及 Python 缓存产物）、`README.md` 与面向 AI 的操作指南 `SKILL.md`。
- **JSON Schema（`schema_version: 1`）**：
  - 新增 `schemas/theme.schema.json`：定义主题色板、字体字号、画布与内容区坐标校验规则。
  - 新增 `schemas/component.schema.json`：定义构件 `slots`、`params`（禁止硬编码十六进制色值）、`text_budget` 与溯源字段。
  - 新增 `schemas/layout.schema.json`：定义版式 `0–1` 相对比例 `regions`、`components_used`、`content_schema` 与场景 `tags`。
- **索引与模板文件**：
  - 新增 `themes/index.json`、`themes/_template.json`、`components/index.json`、`layouts/index.json`。
  - 新增 `analysis/TEMPLATE.md`（六段式 PPT 分析报告模板）及 `analysis/archive/` 归档目录。
  - 新增 `examples/demo_content.json` 示例内容占位文件。
- **渲染引擎与自动化 QA 骨架**：
  - 新增 `renderer/engine.py`：固定 `render_page` / `render_deck` 接口与 `RenderResult` 返回结构，内置 `content_schema` 校验与相对坐标/主题变量解析。
  - 新增 `renderer/components/__init__.py`：构件渲染函数注册表。
  - 新增 `renderer/text_budget.py`：统一实现 `shrink_font` / `truncate_ellipsis` / `wrap_more_lines` 三种超长文字降级策略。
  - 新增 `renderer/qa.py`：实现越界检测、非合法重叠检测与主题色值审计基础能力。
- **测试套件骨架**：
  - 新增 `tests/test_layouts.py`：覆盖 Schema 合法性校验、三层 JSON 文件校验以及文字预算与 QA 辅助函数单元测试。
