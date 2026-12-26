"""PPT-Atoms rendering engine and tag-based free composition package."""

from .composer import (
    compose_deck,
    compose_layout_spec,
    compose_page,
    search_components,
    search_layouts,
    search_themes,
)
from .engine import RenderResult, render_deck, render_page, render_page_from_spec

__all__ = [
    "RenderResult",
    "render_page",
    "render_page_from_spec",
    "render_deck",
    "search_themes",
    "search_components",
    "search_layouts",
    "compose_layout_spec",
    "compose_page",
    "compose_deck",
]
