# Changelog

本文件记录 PPT-Atoms 仓库的所有重要变更（遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 约定）。

每次基于新 PPT 分析并入库时，需追加一条记录，注明日期、来源 PPT、以及新增或复用的 Theme / Component / Layout ID；若 `schemas/*.schema.json` 发生结构性升级，需同时写明 `schema_version` 变更及迁移说明。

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
