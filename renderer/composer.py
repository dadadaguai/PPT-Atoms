"""Tag-based discovery and free-form layout composition (Theme × Component × Layout).

Enables:
1. Searching themes (color/mood/scenario tags), components (capability tags),
   and layouts (scene tags) without loading every JSON definition.
2. Dynamically composing brand-new layouts (`compose_layout_spec`) by mixing
   arbitrary components into grid rows/columns with automatic 0-1 region math
   and full `layout.schema.json` + `QAReport` verification.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import (
    COMPONENTS_DIR,
    LAYOUTS_DIR,
    SCHEMAS_DIR,
    THEMES_DIR,
    RenderResult,
    _load_json,
    render_deck,
    render_page_from_spec,
    validate_against_schema,
)


TAG_ALIASES: dict[str, str] = {
    # Theme colors & moods
    "蓝色": "blue",
    "深蓝": "blue",
    "湖蓝": "blue",
    "青蓝": "blue",
    "科技蓝": "blue",
    "钴蓝": "blue",
    "浅蓝": "sky",
    "钢青": "indigo",
    "海军蓝": "navy",
    "藏青": "navy",
    "红色": "red",
    "正红": "red",
    "绿色": "green",
    "翠绿": "green",
    "墨绿": "green",
    "深绿": "green",
    "正式": "formal",
    "庄重": "formal",
    "稳重": "formal",
    "现代": "modern",
    "商务": "business",
    "咨询": "business",
    "科技": "tech",
    "工程": "tech",
    "互联网": "tech",
    "撞色": "contrast",
    "红蓝撞色": "contrast",
    "高密度": "high-density",
    "汇报": "report",
    "年终汇报": "report",
    "通用": "general",
    # Structure & diagram types
    "封面": "cover",
    "封底": "cover",
    "致谢": "cover",
    "目录": "toc",
    "提纲": "toc",
    "导航": "toc",
    "过渡页": "divider",
    "章节页": "divider",
    "分隔页": "divider",
    "页眉": "header",
    "导语": "lead",
    "结论": "conclusion",
    "页脚": "footer",
    "卡片": "cards",
    "多栏": "columns",
    "双栏": "two-column",
    "三栏": "three-column",
    "四栏": "four-column",
    "网格": "grid",
    "分栏": "split",
    "列表": "list",
    "要点": "list",
    "画廊": "gallery",
    "展陈": "gallery",
    "配图": "media",
    "图文": "media",
    "图文展示": "media",
    "表格": "table",
    "矩阵": "matrix",
    "对比": "comparison",
    "优缺点": "pros-cons",
    "优劣势": "pros-cons",
    "swot": "pros-cons",
    "时间轴": "timeline",
    "里程碑": "timeline",
    "演进": "timeline",
    "编年": "timeline",
    "甘特图": "gantt",
    "排期": "gantt",
    "进度表": "gantt",
    "研究进度": "gantt",
    "生命周期": "lifecycle",
    "阶段演进": "lifecycle",
    "技术路线": "roadmap",
    "规划": "roadmap",
    "流程": "flow",
    "流程图": "flow",
    "步骤条": "flow",
    "工作流": "flow",
    "漏斗": "funnel",
    "转化": "funnel",
    "架构": "architecture",
    "架构图": "architecture",
    "输入输出": "architecture",
    "树状": "tree",
    "大括号": "tree",
    "层级": "pyramid",
    "金字塔": "pyramid",
    "同心圆": "concentric",
    "圈层": "concentric",
    "维恩图": "venn",
    "交集": "venn",
    "四象限": "quadrants",
    "中心辐射": "quadrants",
    "思维导图": "mindmap",
    "树状导图": "mindmap",
    "因果": "cause-effect",
    "问题对策": "cause-effect",
    "指标": "kpi",
    "数据": "kpi",
    "大数字": "kpi",
    "进度环": "progress",
    "占比": "progress",
}


def _normalize_tag_query(q: str) -> list[str]:
    ql = q.strip().lower()
    mapped = TAG_ALIASES.get(ql)
    return [ql, mapped] if mapped and mapped != ql else [ql]


def _matches_tags(
    entry: dict[str, Any], query_tags: list[str] | None, match_all: bool
) -> bool:
    if not query_tags:
        return True
    tags = [t.lower() for t in entry.get("tags", [])]
    haystack = " ".join([entry.get("id", ""), entry.get("name", ""), entry.get("description", ""), *tags]).lower()

    def _hit(q: str) -> bool:
        return any(cand in tags or cand in haystack for cand in _normalize_tag_query(q))

    return all(_hit(q) for q in query_tags) if match_all else any(_hit(q) for q in query_tags)


def sync_all_indexes() -> dict[str, int]:
    """Rebuild themes/components/layouts `index.json` cleanly from individual JSON definitions."""
    counts: dict[str, int] = {}

    # 1. themes/index.json
    themes_idx_path = THEMES_DIR / "index.json"
    existing_t = {
        t["id"]: t for t in _load_json(themes_idx_path).get("themes", [])
    } if themes_idx_path.exists() else {}
    theme_entries = []
    for p in sorted(THEMES_DIR.glob("*.json")):
        if p.name in ("index.json", "_template.json"):
            continue
        doc = _load_json(p)
        tid = doc["id"]
        prev = existing_t.get(tid, {})
        theme_entries.append(
            {
                "id": tid,
                "name": doc["name"],
                "description": doc.get("description", prev.get("description", "")),
                "tags": doc.get("tags", []),
                "primary_color": doc["colors"]["main"],
            }
        )
    themes_idx_path.write_text(
        json.dumps({"schema_version": 1, "themes": theme_entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    counts["themes"] = len(theme_entries)

    # 2. components/index.json
    comps_idx_path = COMPONENTS_DIR / "index.json"
    existing_c = {
        c["id"]: c for c in _load_json(comps_idx_path).get("components", [])
    } if comps_idx_path.exists() else {}
    comp_entries = []
    for p in sorted(COMPONENTS_DIR.glob("C*.json")):
        doc = _load_json(p)
        cid = doc["id"]
        prev = existing_c.get(cid, {})
        comp_entries.append(
            {
                "id": cid,
                "name": doc["name"],
                "tags": doc.get("tags", []),
                "render_fn": doc["render_fn"],
                "thumbnail": prev.get("thumbnail", f"components/thumbnails/{cid}.png"),
            }
        )
    comps_idx_path.write_text(
        json.dumps({"schema_version": 1, "components": comp_entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    counts["components"] = len(comp_entries)

    # 3. layouts/index.json
    lays_idx_path = LAYOUTS_DIR / "index.json"
    existing_l = {
        l["id"]: l for l in _load_json(lays_idx_path).get("layouts", [])
    } if lays_idx_path.exists() else {}
    lay_entries = []
    for p in sorted(LAYOUTS_DIR.glob("L*.json")):
        doc = _load_json(p)
        lid = doc["id"]
        prev = existing_l.get(lid, {})
        lay_entries.append(
            {
                "id": lid,
                "name": doc["name"],
                "tags": doc.get("tags", []),
                "components_used": doc.get("components_used", []),
                "thumbnail": prev.get("thumbnail", f"layouts/thumbnails/{lid}.png"),
            }
        )
    lays_idx_path.write_text(
        json.dumps({"schema_version": 1, "layouts": lay_entries}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    counts["layouts"] = len(lay_entries)
    return counts


def search_themes(tags: list[str] | None = None, match_all: bool = False) -> list[dict[str, Any]]:
    """Return theme entries matching any (or all) of `tags`."""
    index = _load_json(THEMES_DIR / "index.json")
    return [t for t in index.get("themes", []) if _matches_tags(t, tags, match_all)]


def search_components(tags: list[str] | None = None, match_all: bool = False) -> list[dict[str, Any]]:
    """Return component entries matching any (or all) of `tags`."""
    index = _load_json(COMPONENTS_DIR / "index.json")
    return [c for c in index.get("components", []) if _matches_tags(c, tags, match_all)]


_MEDIA_HEAVY_COMPONENTS = {
    "C18_progress_cards",
    "C21_timeline_milestones",
    "C23_exhibit_wall",
    "C26_io_architecture",
}


def layout_has_media_slot(layout_id: str) -> bool:
    """Return True if a layout relies on image/media slots (requires real image files)."""
    layout = _load_json(LAYOUTS_DIR / f"{layout_id}.json")
    if "media" in layout.get("tags", []):
        return True
    if set(layout.get("components_used", [])) & _MEDIA_HEAVY_COMPONENTS:
        return True
    props = layout.get("content_schema", {}).get("properties", {})
    for reg_schema in props.values():
        if isinstance(reg_schema, dict):
            req = reg_schema.get("required", [])
            sub_props = reg_schema.get("properties", {})
            if "media" in req or "media" in sub_props or "image" in sub_props:
                return True
    return False


def search_layouts(
    tags: list[str] | None = None,
    match_all: bool = False,
    *,
    include_media: bool = True,
) -> list[dict[str, Any]]:
    """Return layout entries matching any (or all) of `tags`."""
    index = _load_json(LAYOUTS_DIR / "index.json")
    items = []
    for entry in index.get("layouts", []):
        if not _matches_tags(entry, tags, match_all):
            continue
        layout_doc = _load_json(LAYOUTS_DIR / f"{entry['id']}.json")
        has_media = entry.get("has_media_slot")
        if has_media is None:
            has_media = layout_has_media_slot(entry["id"])
        if not include_media and has_media:
            continue
        req_keys = list(layout_doc.get("content_schema", {}).get("required", []))
        items.append({**entry, "has_media_slot": bool(has_media), "required_keys": req_keys})
    return items


def compose_layout_spec(
    *,
    layout_id: str = "L99_composed_custom",
    name: str = "自由组合动态版式",
    tags: list[str] | None = None,
    rows: list[list[dict[str, Any]]],
    include_header: bool = True,
    header_params: dict[str, Any] | None = None,
    include_lead: bool = False,
    lead_params: dict[str, Any] | None = None,
    include_conclusion: bool = False,
    row_weights: list[float] | None = None,
    gap_x: float = 0.020,
    gap_y: float = 0.028,
) -> dict[str, Any]:
    """Build a schema-valid `layout_spec` by arranging chosen components into grid rows.

    Each item in `rows[r]` is a dict:
      {
        "key": "left_panel",             # region & content key
        "component": "C09_brace_tree",   # component id
        "weight": 1.0,                   # optional relative width in row
        "params": {...}                  # optional region param overrides
      }
    """
    regions: dict[str, Any] = {}
    components_used: list[str] = []
    required_keys: list[str] = []
    schema_props: dict[str, Any] = {}

    def _track_comp(cid: str) -> None:
        if cid not in components_used:
            components_used.append(cid)

    cur_y = 0.0
    if include_header:
        hh = 0.095
        regions["header"] = {
            "x": 0.0,
            "y": 0.0,
            "w": 1.0,
            "h": hh,
            "component": "C05_section_header",
            "content_key": "header",
            **({"params": header_params} if header_params else {}),
        }
        _track_comp("C05_section_header")
        required_keys.append("header")
        schema_props["header"] = {
            "type": "object",
            "required": ["badge", "title"],
            "properties": {"badge": {"type": "string"}, "title": {"type": "string"}},
        }
        cur_y = hh + 0.030

    if include_lead:
        lh = 0.115
        regions["lead"] = {
            "x": 0.0,
            "y": round(cur_y, 4),
            "w": 1.0,
            "h": lh,
            "component": "C06_lead_banner",
            "content_key": "lead",
            **({"params": lead_params} if lead_params else {}),
        }
        _track_comp("C06_lead_banner")
        required_keys.append("lead")
        schema_props["lead"] = {
            "type": "object",
            "required": ["points"],
            "properties": {"points": {"type": "array", "minItems": 1}},
        }
        cur_y += lh + gap_y

    bottom_reserved = 0.0
    if include_conclusion:
        bottom_reserved = 0.096 + gap_y

    body_h = max(0.20, 1.0 - cur_y - bottom_reserved)
    n_rows = len(rows)
    if n_rows > 0:
        r_weights = row_weights if (row_weights and len(row_weights) == n_rows) else [1.0] * n_rows
        total_rw = sum(r_weights)
        if n_rows > 1 and min(r_weights) / total_rw < (0.18 if n_rows <= 3 else 0.14):
            raise ValueError(
                f"compose_layout_spec row_weights {r_weights} produce an overly thin row; "
                "keep row proportions visually balanced."
            )
        usable_h = body_h - gap_y * (n_rows - 1)

        ry = cur_y
        for ri, row in enumerate(rows):
            rh = usable_h * (r_weights[ri] / total_rw)
            n_cols = len(row)
            c_weights = [float(col.get("weight", 1.0)) for col in row]
            total_cw = sum(c_weights)
            if n_cols > 1 and min(c_weights) / total_cw < (0.18 if n_cols <= 3 else 0.14):
                raise ValueError(
                    f"compose_layout_spec column weights {c_weights} in row {ri} produce an overly narrow card; "
                    "keep sibling column proportions visually balanced."
                )
            usable_w = 1.0 - gap_x * (n_cols - 1)

            cx = 0.0
            for ci, col in enumerate(row):
                cw = usable_w * (c_weights[ci] / total_cw)
                key = col["key"]
                cid = col["component"]
                reg: dict[str, Any] = {
                    "x": round(cx, 4),
                    "y": round(ry, 4),
                    "w": round(cw, 4),
                    "h": round(rh, 4),
                    "component": cid,
                    "content_key": col.get("content_key", key),
                }
                if col.get("params"):
                    reg["params"] = col["params"]
                regions[key] = reg
                _track_comp(cid)
                required_keys.append(col.get("content_key", key))
                schema_props[col.get("content_key", key)] = {"type": "object"}
                cx += cw + gap_x
            ry += rh + gap_y

    if include_conclusion:
        regions["conclusion"] = {
            "x": 0.0,
            "y": round(1.0 - 0.096, 4),
            "w": 1.0,
            "h": 0.096,
            "component": "C08_tag_conclusion_bar",
            "content_key": "conclusion",
        }
        _track_comp("C08_tag_conclusion_bar")
        required_keys.append("conclusion")
        schema_props["conclusion"] = {
            "type": "object",
            "required": ["tag", "text"],
            "properties": {"tag": {"type": "string"}, "text": {"type": "string"}},
        }

    spec = {
        "schema_version": 1,
        "id": layout_id,
        "name": name,
        "tags": tags or ["自由组合", "动态版式"],
        "components_used": components_used,
        "regions": regions,
        "content_schema": {
            "type": "object",
            "required": required_keys,
            "additionalProperties": False,
            "properties": schema_props,
        },
    }
    validate_against_schema(spec, _load_json(SCHEMAS_DIR / "layout.schema.json"))
    return spec


def compose_page(
    theme_id: str,
    layout_spec: dict[str, Any],
    content: dict[str, Any],
    out_path: str,
) -> RenderResult:
    """Render a dynamically composed layout spec with any theme."""
    return render_page_from_spec(theme_id, layout_spec, content, out_path)


def compose_deck(
    theme_id: str,
    pages: list[dict[str, Any]],
    out_path: str,
    *,
    deck_style: dict[str, Any] | None = None,
) -> list[RenderResult]:
    """Render a mixed deck containing `layout_id` and/or `layout_spec` pages."""
    return render_deck(theme_id, pages, None, out_path, deck_style=deck_style)
