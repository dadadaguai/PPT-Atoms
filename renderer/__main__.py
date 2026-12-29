"""CLI entrypoint (`python -m renderer` / `ppt-atoms`) for cross-agent Skill workflows."""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

from .composer import (
    compose_deck,
    layout_has_media_slot,
    search_components,
    search_layouts,
    search_themes,
    sync_all_indexes,
)
from .engine import REPO_ROOT, load_component, load_layout, load_theme
from .media_extractor import extract_media_from_path
from .qa import run_deck_qa

EXAMPLES_DIR = REPO_ROOT / "examples"


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


def _find_layout_example(layout_id: str) -> dict[str, Any] | None:
    """Locate a verified runnable `content` example for `layout_id` from `examples/`."""
    if not EXAMPLES_DIR.exists():
        return None
    for fp in sorted(EXAMPLES_DIR.glob("demo*_content.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        for page in data.get("pages", []):
            if page.get("layout_id") == layout_id and isinstance(page.get("content"), dict):
                return page["content"]
    return None


def _find_component_example(component_id: str) -> dict[str, Any] | None:
    """Locate a verified runnable slot payload example for `component_id` from `examples/`."""
    if not EXAMPLES_DIR.exists():
        return None
    layout_cache: dict[str, dict[str, Any]] = {}
    for fp in sorted(EXAMPLES_DIR.glob("demo*_content.json")):
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue
        for page in data.get("pages", []):
            lid = page.get("layout_id")
            if not lid:
                continue
            if lid not in layout_cache:
                try:
                    layout_cache[lid] = load_layout(lid)
                except Exception:
                    continue
            layout = layout_cache[lid]
            content = page.get("content", {})
            for rname, reg in layout.get("regions", {}).items():
                if reg.get("component") == component_id:
                    ckey = reg.get("content_key", rname)
                    if ckey in content and isinstance(content[ckey], dict):
                        return content[ckey]
    return None


def _cmd_catalog(args: argparse.Namespace) -> int:
    payload: dict[str, Any] = {}
    if args.kind in ("all", "themes"):
        payload["themes"] = [
            {
                "id": t["id"],
                "name": t["name"],
                "primary": t.get("primary_color"),
                "tags": t.get("tags", []),
            }
            for t in search_themes(None)
        ]
    if args.kind in ("all", "components"):
        payload["components"] = [
            {
                "id": c["id"],
                "name": c["name"],
                "tags": c.get("tags", []),
            }
            for c in search_components(None)
        ]
    if args.kind in ("all", "layouts"):
        payload["layouts"] = [
            {
                "id": l["id"],
                "name": l["name"],
                "has_media_slot": l["has_media_slot"],
                "required_keys": l.get("required_keys", []),
                "components_used": l.get("components_used", []),
                "tags": l.get("tags", []),
            }
            for l in search_layouts(None, include_media=not args.no_media)
        ]
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    if args.kind == "layouts":
        results = search_layouts(args.tags or None, match_all=args.match_all, include_media=not args.no_media)
    elif args.kind == "themes":
        results = search_themes(args.tags or None, match_all=args.match_all)
    else:
        results = search_components(args.tags or None, match_all=args.match_all)

    out: dict[str, Any] = {"kind": args.kind, "count": len(results), "items": results}
    if not results and args.match_all and args.tags:
        if args.kind == "layouts":
            fallback = search_layouts(args.tags, match_all=False, include_media=not args.no_media)
        elif args.kind == "themes":
            fallback = search_themes(args.tags, match_all=False)
        else:
            fallback = search_components(args.tags, match_all=False)
        out["fallback_or_matches"] = fallback[:8]
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    if args.theme:
        payload = load_theme(args.theme)
    elif args.component:
        payload = dict(load_component(args.component))
        ex = _find_component_example(args.component)
        if ex is not None:
            payload["example_payload"] = ex
    elif args.layout:
        payload = dict(load_layout(args.layout))
        payload["has_media_slot"] = layout_has_media_slot(args.layout)
        ex = _find_layout_example(args.layout)
        if ex is not None:
            payload["example_payload"] = ex
    else:
        raise ValueError("Specify one of --theme, --component, or --layout.")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_extract_media(args: argparse.Namespace) -> int:
    manifest = extract_media_from_path(
        args.input,
        args.out,
        min_px=args.min_px,
        dpi=args.dpi,
        enable_ocr=args.ocr,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


def _cmd_sync_index(args: argparse.Namespace) -> int:
    counts = sync_all_indexes()
    print(json.dumps({"synced": True, "counts": counts}, ensure_ascii=False, indent=2))
    return 0


def _cmd_pack_skill(args: argparse.Namespace) -> int:
    out_zip = Path(args.out)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    prefix = "" if args.format == "flat" else "ppt-atoms/"
    root_files = ["SKILL.md", "pyproject.toml", "LICENSE"]
    runtime_dirs = ["schemas", "renderer", "themes", "components", "layouts"]

    added = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in root_files:
            src = REPO_ROOT / fname
            if src.is_file():
                zf.write(src, f"{prefix}{fname}")
                added += 1
        for dname in runtime_dirs:
            dpath = REPO_ROOT / dname
            if not dpath.is_dir():
                continue
            for p in sorted(dpath.rglob("*")):
                if not p.is_file():
                    continue
                if "__pycache__" in p.parts or "thumbnails" in p.parts or p.suffix == ".pyc":
                    continue
                zf.write(p, f"{prefix}{p.relative_to(REPO_ROOT).as_posix()}")
                added += 1
        if args.include_examples and EXAMPLES_DIR.is_dir():
            for p in sorted(EXAMPLES_DIR.glob("demo*_content.json")):
                zf.write(p, f"{prefix}examples/{p.name}")
                added += 1

    print(
        json.dumps(
            {
                "out_path": str(out_zip.resolve()),
                "format": args.format,
                "files_packed": added,
                "size_kb": round(out_zip.stat().st_size / 1024.0, 1),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    spec_path = Path(args.input)
    with spec_path.open("r", encoding="utf-8") as fh:
        deck_data: dict[str, Any] = json.load(fh)

    theme_id = args.theme or deck_data["theme_id"]
    pages = deck_data.get("pages", [])
    deck_style = dict(deck_data.get("deck_style") or {})
    if args.header_variant:
        deck_style["header_variant"] = args.header_variant

    results = compose_deck(theme_id, pages, args.out, deck_style=deck_style or None)
    deck_qa = run_deck_qa(results)

    summary = []
    for idx, res in enumerate(results, 1):
        qa = res.qa_report
        summary.append(
            {
                "slide": idx,
                "ok": res.ok,
                "qa_passed": bool(qa and qa.passed),
                "strict_passed": bool(qa and qa.strict_passed and not res.text_overflows),
                "header_variant": res.header_variant,
                "shapes_added": res.shapes_added,
                "out_of_bounds": qa.out_of_bounds if qa else [],
                "overlaps": qa.overlaps if qa else [],
                "non_theme_colors": qa.non_theme_colors if qa else [],
                "text_overflows": res.text_overflows,
                "font_issues": qa.font_issues if qa else [],
                "hollow_regions": qa.hollow_regions if qa else [],
                "imbalanced_siblings": qa.imbalanced_siblings if qa else [],
                "placeholder_leaks": qa.placeholder_leaks if qa else [],
                "region_metrics": qa.region_metrics if qa else [],
                "warnings": res.warnings,
            }
        )

    passed_flag = deck_qa.strict_passed if args.strict else deck_qa.passed
    print(
        json.dumps(
            {
                "out_path": str(Path(args.out).resolve()),
                "theme_id": theme_id,
                "slides": len(results),
                "all_qa_passed": deck_qa.passed,
                "strict_qa_passed": deck_qa.strict_passed,
                "deck_qa": {
                    "header_variants_used": deck_qa.header_variants_used,
                    "header_inconsistency": deck_qa.header_inconsistency,
                    "font_issues": deck_qa.font_issues,
                    "hollow_regions": deck_qa.hollow_regions,
                    "severe_hollow_regions": deck_qa.severe_hollow_regions,
                    "imbalanced_siblings": deck_qa.imbalanced_siblings,
                    "placeholder_leaks": deck_qa.placeholder_leaks,
                    "navigation_warnings": deck_qa.navigation_warnings,
                },
                "results": summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if passed_flag else 1


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for PPT-Atoms."""
    parser = argparse.ArgumentParser(
        prog="ppt-atoms",
        description="PPT-Atoms CLI: catalog discovery, tag search, schema inspection, and QA-audited PPTX rendering.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_cat = sub.add_parser("catalog", help="List compact catalog of all themes, components, and layouts.")
    p_cat.add_argument("--kind", choices=("all", "themes", "components", "layouts"), default="all")
    p_cat.add_argument("--no-media", action="store_true", help="Exclude layouts that require image/media slots.")
    p_cat.set_defaults(func=_cmd_catalog)

    p_search = sub.add_parser("search", help="Search themes, components, or layouts by tags.")
    p_search.add_argument("--kind", choices=("themes", "components", "layouts"), required=True)
    p_search.add_argument("--tags", nargs="*", default=[], help="Tag keywords to filter by.")
    p_search.add_argument("--all", dest="match_all", action="store_true", help="Require all tags to match.")
    p_search.add_argument("--no-media", action="store_true", help="Exclude layouts with image/media slots.")
    p_search.set_defaults(func=_cmd_search)

    p_inspect = sub.add_parser("inspect", help="Print full JSON spec/schema plus runnable example_payload.")
    grp = p_inspect.add_mutually_exclusive_group(required=True)
    grp.add_argument("--theme", help="Theme ID (e.g. sky-internet-blue)")
    grp.add_argument("--component", help="Component ID (e.g. C32_pyramid_layers)")
    grp.add_argument("--layout", help="Layout ID (e.g. L40_pyramid_layers_page)")
    p_inspect.set_defaults(func=_cmd_inspect)

    p_render = sub.add_parser("render", help="Render a deck JSON payload to PPTX and run full QA audit.")
    p_render.add_argument("--input", "-i", required=True, help="Path to deck JSON ({theme_id, pages, deck_style?}).")
    p_render.add_argument("--out", "-o", required=True, help="Output .pptx path.")
    p_render.add_argument("--theme", help="Optional theme ID override.")
    p_render.add_argument(
        "--header-variant",
        choices=("auto", "full_bar", "pill", "open_numeral", "left_bar", "per_slide"),
        help="Optional deck-wide section_header variant override (default: auto-unify).",
    )
    p_render.add_argument(
        "--strict",
        action="store_true",
        help="Fail exit code on text overflows, <12pt/>32pt font violations, severe hollow cards (<15%%), or inconsistent headers.",
    )
    p_render.set_defaults(func=_cmd_render)

    p_sync = sub.add_parser("sync-index", help="Rebuild themes/components/layouts index.json from atom files.")
    p_sync.set_defaults(func=_cmd_sync_index)

    p_ext = sub.add_parser(
        "extract-media",
        help="Extract images and native charts (with chart_data) from DOCX, PDF, PPTX, XLSX, or folders.",
    )
    p_ext.add_argument("--input", "-i", required=True, help="Source .docx, .pdf, .pptx, .xlsx, image, or directory.")
    p_ext.add_argument("--out", "-o", required=True, help="Output directory for extracted PNGs & media_manifest.json.")
    p_ext.add_argument("--min-px", type=int, default=80, help="Minimum width/height in pixels to keep.")
    p_ext.add_argument("--dpi", type=int, default=220, help="Render DPI for PDF vector figure cropping.")
    p_ext.add_argument("--ocr", action="store_true", help="Attach local OCR text snippets if rapidocr is installed.")
    p_ext.set_defaults(func=_cmd_extract_media)

    p_pack = sub.add_parser("pack-skill", help="Package a clean, lightweight runtime Skill .zip (root SKILL.md).")
    p_pack.add_argument("--out", "-o", default="ppt-atoms-skill.zip", help="Output .zip path.")
    p_pack.add_argument(
        "--format",
        choices=("flat", "wrapped"),
        default="flat",
        help="'flat' places SKILL.md at zip root (Trae/.skill); 'wrapped' nests under ppt-atoms/.",
    )
    p_pack.add_argument(
        "--include-examples",
        action="store_true",
        help="Include examples/demo*_content.json so `inspect` outputs example_payload inside the zip.",
    )
    p_pack.set_defaults(func=_cmd_pack_skill)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
