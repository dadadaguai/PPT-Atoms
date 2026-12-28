"""CLI entrypoint (`python -m renderer` / `ppt-atoms`) for cross-agent Skill workflows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .composer import (
    compose_deck,
    search_components,
    search_layouts,
    search_themes,
)
from .engine import load_component, load_layout, load_theme


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


def _cmd_search(args: argparse.Namespace) -> int:
    searchers = {
        "themes": search_themes,
        "components": search_components,
        "layouts": search_layouts,
    }
    results = searchers[args.kind](args.tags or None, match_all=args.match_all)
    print(json.dumps({"kind": args.kind, "count": len(results), "items": results}, ensure_ascii=False, indent=2))
    return 0


def _cmd_inspect(args: argparse.Namespace) -> int:
    if args.theme:
        payload = load_theme(args.theme)
    elif args.component:
        payload = load_component(args.component)
    elif args.layout:
        payload = load_layout(args.layout)
    else:
        raise ValueError("Specify one of --theme, --component, or --layout.")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    spec_path = Path(args.input)
    with spec_path.open("r", encoding="utf-8") as fh:
        deck_data: dict[str, Any] = json.load(fh)

    theme_id = args.theme or deck_data["theme_id"]
    pages = deck_data.get("pages", [])
    results = compose_deck(theme_id, pages, args.out)

    summary = []
    all_passed = True
    for idx, res in enumerate(results, 1):
        qa_ok = bool(res.qa_report and res.qa_report.passed)
        has_overflow = bool(res.text_overflows)
        if not qa_ok or (args.strict and has_overflow):
            all_passed = False
        summary.append(
            {
                "slide": idx,
                "ok": res.ok,
                "qa_passed": qa_ok,
                "shapes_added": res.shapes_added,
                "out_of_bounds": res.qa_report.out_of_bounds if res.qa_report else [],
                "overlaps": res.qa_report.overlaps if res.qa_report else [],
                "non_theme_colors": res.qa_report.non_theme_colors if res.qa_report else [],
                "text_overflows": res.text_overflows,
                "warnings": res.warnings,
            }
        )

    print(
        json.dumps(
            {
                "out_path": str(Path(args.out).resolve()),
                "theme_id": theme_id,
                "slides": len(results),
                "all_qa_passed": all_passed,
                "results": summary,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if all_passed else 1


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for PPT-Atoms."""
    parser = argparse.ArgumentParser(
        prog="ppt-atoms",
        description="PPT-Atoms CLI: tag search, schema inspection, and QA-checked PPTX rendering.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search themes, components, or layouts by tags.")
    p_search.add_argument("--kind", choices=("themes", "components", "layouts"), required=True)
    p_search.add_argument("--tags", nargs="*", default=[], help="Tag keywords to filter by.")
    p_search.add_argument("--all", dest="match_all", action="store_true", help="Require all tags to match.")
    p_search.set_defaults(func=_cmd_search)

    p_inspect = sub.add_parser("inspect", help="Print full JSON spec/schema for a theme, component, or layout.")
    grp = p_inspect.add_mutually_exclusive_group(required=True)
    grp.add_argument("--theme", help="Theme ID (e.g. sky-internet-blue)")
    grp.add_argument("--component", help="Component ID (e.g. C32_pyramid_layers)")
    grp.add_argument("--layout", help="Layout ID (e.g. L40_pyramid_layers_page)")
    p_inspect.set_defaults(func=_cmd_inspect)

    p_render = sub.add_parser("render", help="Render a deck JSON payload to PPTX and run QA.")
    p_render.add_argument("--input", "-i", required=True, help="Path to deck JSON ({theme_id, pages}).")
    p_render.add_argument("--out", "-o", required=True, help="Output .pptx path.")
    p_render.add_argument("--theme", help="Optional theme ID override.")
    p_render.add_argument("--strict", action="store_true", help="Fail exit code on text_overflows too.")
    p_render.set_defaults(func=_cmd_render)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
