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


def _matches_tags(
    entry: dict[str, Any], query_tags: list[str] | None, match_all: bool
) -> bool:
    if not query_tags:
        return True
    tags = [t.lower() for t in entry.get("tags", [])]
    haystack = " ".join([entry.get("name", ""), entry.get("description", ""), *tags]).lower()

    def _hit(q: str) -> bool:
        ql = q.lower()
        return ql in tags or ql in haystack

    return all(_hit(q) for q in query_tags) if match_all else any(_hit(q) for q in query_tags)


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
