"""PPT-Atoms rendering engine and tag-based free composition package."""

from .composer import (
    compose_deck,
    compose_layout_spec,
    compose_page,
    layout_has_media_slot,
    search_components,
    search_layouts,
    search_themes,
)
from .engine import RenderResult, render_deck, render_page, render_page_from_spec
from .media_extractor import (
    extract_docx_media,
    extract_media_from_path,
    extract_pdf_media,
    extract_pptx_media,
    extract_xlsx_media,
)
from .qa import DeckQAReport, QAReport, run_deck_qa

__all__ = [
    "RenderResult",
    "QAReport",
    "DeckQAReport",
    "run_deck_qa",
    "render_page",
    "render_page_from_spec",
    "render_deck",
    "extract_docx_media",
    "extract_pdf_media",
    "extract_pptx_media",
    "extract_xlsx_media",
    "extract_media_from_path",
    "layout_has_media_slot",
    "search_themes",
    "search_components",
    "search_layouts",
    "compose_layout_spec",
    "compose_page",
    "compose_deck",
]
