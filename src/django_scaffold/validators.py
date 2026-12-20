"""Validation helpers for project names and target paths."""

from __future__ import annotations

import keyword
import re
from pathlib import Path

PROJECT_NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$")

RESERVED_NAMES: frozenset[str] = frozenset(
    {
        "config",
        "django",
        "celery",
        "redis",
        "flower",
        "gunicorn",
        "psycopg2",
        "rest_framework",
        "corsheaders",
        "whitenoise",
        "pillow",
        "pip",
        "site",
        "test",
        "tests",
        "venv",
        "env",
        "manage",
    }
)


def to_project_slug(project_name: str) -> str:
    """Convert hyphens to underscores for safe database/identifier usage."""
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", project_name.strip()).strip("_").lower()
    return slug or "django_app"


def validate_project_name(name: str) -> str:
    """Validate project directory/name and return stripped name.

    Raises ValueError with an actionable message when invalid.
    """
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Project name cannot be empty.")

    if not PROJECT_NAME_PATTERN.match(cleaned):
        raise ValueError(
            f"Invalid project name '{cleaned}'. Start with a letter and use only "
            "letters, numbers, hyphens (-), or underscores (_)."
        )

    slug = to_project_slug(cleaned)
    if keyword.iskeyword(slug) or keyword.iskeyword(cleaned):
        raise ValueError(f"'{cleaned}' is a reserved Python keyword. Choose a different name.")

    if slug in RESERVED_NAMES:
        raise ValueError(
            f"'{cleaned}' conflicts with a Python/Django package name. Choose a different name."
        )

    return cleaned


def validate_target_directory(target_dir: Path, force: bool = False) -> Path:
    """Ensure target directory does not exist with files unless `force=True`."""
    if target_dir.exists():
        if target_dir.is_file():
            raise ValueError(f"Target path '{target_dir}' already exists as a file.")
        existing_entries = [p for p in target_dir.iterdir() if p.name != ".DS_Store"]
        if existing_entries and not force:
            raise ValueError(
                f"Directory '{target_dir}' already exists and is not empty. "
                "Choose another name or pass --force to overwrite scaffold files."
            )
    return target_dir
