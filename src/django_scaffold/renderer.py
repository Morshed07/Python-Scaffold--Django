"""Jinja2 template loader backed by package resources."""

from __future__ import annotations

from typing import Any

from jinja2 import Environment, PackageLoader


def get_template_environment() -> Environment:
    """Create a Jinja2 environment loading templates bundled inside `django_scaffold`."""
    return Environment(
        loader=PackageLoader("django_scaffold", "templates"),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def render_template(template_path: str, context: dict[str, Any] | None = None) -> str:
    """Render a packaged Jinja2 template with the given context dictionary."""
    env = get_template_environment()
    template = env.get_template(template_path)
    return template.render(**(context or {}))
