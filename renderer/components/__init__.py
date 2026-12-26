"""Component renderer registry.

Each component module in `renderer/components/` registers its `render_fn` here.
"""

from __future__ import annotations

from typing import Any, Callable

ComponentRenderFn = Callable[..., dict[str, Any]]

COMPONENT_REGISTRY: dict[str, ComponentRenderFn] = {}


def register_component(name: str) -> Callable[[ComponentRenderFn], ComponentRenderFn]:
    """Decorator to register a component render function by name."""

    def decorator(fn: ComponentRenderFn) -> ComponentRenderFn:
        COMPONENT_REGISTRY[name] = fn
        return fn

    return decorator


def get_component_renderer(name: str) -> ComponentRenderFn:
    """Retrieve a registered component renderer by its `render_fn` name."""
    if name not in COMPONENT_REGISTRY:
        raise KeyError(
            f"Component renderer '{name}' is not registered. "
            f"Available: {sorted(COMPONENT_REGISTRY.keys())}"
        )
    return COMPONENT_REGISTRY[name]
