# PPT-Atoms

一个**领域通用、高信息密度、可校验、可测试**的 PPT 设计体系数据仓库（Theme + Component + Layout 三层原子模型）及自由组合渲染引擎。

## 核心理念

将高质量 PPT 排版经验从自然语言描述升级为**结构化数据 + 可执行渲染器**。无论原始模板来自何种行业（科研答辩、年终述职、商业汇报、技术方案），沉淀后的构件与版式均为**通用视觉原子**，可按标签检索并跨主题自由重组：

- **Theme（主题层）**：提供色值、字体、画布尺寸、内容区坐标及风格 `tags`（`themes/*.json`）。
- **Component（构件层）**：定义视觉元件的插槽（`slots`）、参数（只引用 `theme.*` 变量，严禁硬编码色值或英寸数）及文字预算（`text_budget`）（`components/*.json`）。
- **Layout（布局层）**：使用 `0–1` 相对比例坐标（`regions`）组合构件，声明 `content_schema` 和场景 `tags`（`layouts/*.json`）。

> 替换主题无需改动构件与布局；也可通过 `composer.compose_layout_spec` 按标签跨模板自由拼装全新版式。

## 目录结构

```text
PPT-Atoms/
├── SKILL.md                     # 给 AI 阅读的操作与检索指南
├── schemas/                     # JSON Schema 校验定义
│   ├── theme.schema.json
│   ├── component.schema.json
│   └── layout.schema.json
├── themes/                      # 主题库（含 index.json 与 _template.json）
├── components/                  # 构件库（含 index.json 与 thumbnails/）
├── layouts/                     # 版式库（含 index.json 与 thumbnails/）
├── renderer/                    # 渲染引擎、文字预算与自动化 QA
│   ├── engine.py
│   ├── text_budget.py
│   ├── qa.py
│   └── components/
├── analysis/                    # PPT 分析报告模板与历史归档
│   ├── TEMPLATE.md
│   └── archive/
├── examples/                    # 示例内容数据与输出样例
├── tests/                       # Schema 校验与版式渲染测试
│   └── test_layouts.py
└── CHANGELOG.md
```

## 快速开始

```bash
# 安装依赖（Python 3.10+）
pip install -e ".[dev]"

# 运行 Schema 校验与测试
pytest
```

## 新增 PPT 入库标准流程

1. **提供素材**：准备完整 PPT 或逐页截图。
2. **产出分析报告**：按 [analysis/TEMPLATE.md](analysis/TEMPLATE.md) 模板输出主题/构件/布局判定，并存档至 `analysis/archive/`。
3. **人工确认去重**：复核“建议复用”条目，避免重复造相似构件/版式。
4. **生成 JSON**：按分析报告中的指令生成对应 `themes/`、`components/`、`layouts/` JSON 文件。
5. **本地校验三连**：Schema 校验 → 正常/极限内容渲染 → 自动化 QA（防溢出、防越界、防硬编码色值）。
6. **提交入库**：更新各层 `index.json` 与 `CHANGELOG.md` 后提交。

## 路线图

- **阶段一（MVP 验证）**：搭建仓库骨架，跑通 4 个代表性版式的全链路（数据 → 渲染 → 测试）。
- **阶段二（打标与预算）**：完善场景 `tags` 检索体系与实测校准 `text_budget`。
- **阶段三（批量迁移）**：批量迁移常用版式并做好相似构件去重。
- **阶段四（持续迭代）**：每份新 PPT 走标准六步循环持续沉淀。
