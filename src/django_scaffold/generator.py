"""Core project generation engine."""

from __future__ import annotations

import os
import secrets
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console

from django_scaffold.features import (
    build_requirements,
    get_install_packages,
    resolve_features,
)
from django_scaffold.renderer import render_template
from django_scaffold.validators import (
    to_project_slug,
    validate_project_name,
    validate_target_directory,
)


class ScaffoldError(RuntimeError):
    """Raised when project generation or environment setup fails."""


@dataclass(frozen=True)
class ScaffoldOptions:
    project_name: str
    features: list[str]
    base_dir: Path = Path(".")
    skip_venv: bool = False
    init_git: bool = True
    force: bool = False


@dataclass(frozen=True)
class ScaffoldResult:
    project_name: str
    project_slug: str
    project_dir: Path
    features: list[str]
    auto_added_features: list[str]
    created_files: list[Path]
    venv_created: bool
    git_initialized: bool


def _write_text_file(path: Path, content: str, executable: bool = False) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    if executable and os.name != "nt":
        current_mode = path.stat().st_mode
        path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _run_step(cmd: list[str], cwd: Path, step_label: str) -> None:
    try:
        subprocess.run(
            cmd,
            cwd=cwd,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except FileNotFoundError as exc:
        raise ScaffoldError(f"{step_label} failed: executable '{cmd[0]}' was not found.") from exc
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or exc.stdout or "").strip()
        tail = "\n".join(stderr.splitlines()[-12:]) if stderr else f"exit code {exc.returncode}"
        raise ScaffoldError(f"{step_label} failed:\n{tail}") from exc


def generate_project(
    options: ScaffoldOptions,
    console: Console | None = None,
) -> ScaffoldResult:
    """Generate a production-ready Django project from templates and optional venv/git setup."""
    active_console = console or Console()

    project_name = validate_project_name(options.project_name)
    project_slug = to_project_slug(project_name)
    ordered_features, auto_added = resolve_features(options.features)

    project_dir = (options.base_dir.expanduser().resolve()) / project_name
    validate_target_directory(project_dir, force=options.force)
    project_dir.mkdir(parents=True, exist_ok=True)

    context = {
        "project_name": project_name,
        "project_slug": project_slug,
        "features": ordered_features,
        "dev_secret_key": secrets.token_urlsafe(50),
        "prod_secret_key": secrets.token_urlsafe(50),
    }

    created_files: list[Path] = []

    # 1. Core Django project & split settings
    template_mappings: list[tuple[str, str, bool]] = [
        ("django/manage.py.j2", "manage.py", True),
        ("django/apps_init.py.j2", "apps/__init__.py", False),
        ("django/config_init.py.j2", "config/__init__.py", False),
        ("django/urls.py.j2", "config/urls.py", False),
        ("django/wsgi.py.j2", "config/wsgi.py", False),
        ("django/asgi.py.j2", "config/asgi.py", False),
        ("django/settings/__init__.py.j2", "config/settings/__init__.py", False),
        ("django/settings/base.py.j2", "config/settings/base.py", False),
        ("django/settings/development.py.j2", "config/settings/development.py", False),
        ("django/settings/production.py.j2", "config/settings/production.py", False),
        ("project/env.development.j2", ".env.development", False),
        ("project/env.production.j2", ".env.production", False),
        ("project/env.example.j2", ".env.example", False),
        ("project/gitignore.j2", ".gitignore", False),
        ("project/README.md.j2", "README.md", False),
    ]

    if "celery" in ordered_features:
        template_mappings.append(("django/celery.py.j2", "config/celery.py", False))

    if "docker" in ordered_features:
        template_mappings.extend(
            [
                ("docker/Dockerfile.j2", "Dockerfile", False),
                ("docker/docker-compose.yml.j2", "docker-compose.yml", False),
                ("docker/entrypoint.sh.j2", "entrypoint.sh", True),
                ("docker/dockerignore.j2", ".dockerignore", False),
            ]
        )

    if "nginx" in ordered_features:
        template_mappings.append(("docker/nginx.conf.j2", "nginx/default.conf", False))

    with active_console.status("[bold cyan]Rendering project architecture & templates..."):
        for template_rel, output_rel, is_exec in template_mappings:
            rendered = render_template(template_rel, context)
            written = _write_text_file(project_dir / output_rel, rendered, executable=is_exec)
            created_files.append(written)

        req_path = _write_text_file(
            project_dir / "requirements.txt",
            build_requirements(ordered_features),
        )
        created_files.append(req_path)

        # Ensure standard templates directory exists so Django's DIRS check stays clean
        (project_dir / "templates").mkdir(parents=True, exist_ok=True)

    # 2. Virtual environment & dependency installation
    venv_created = False
    if not options.skip_venv:
        venv_dir = project_dir / "venv"
        with active_console.status("[bold cyan]Creating isolated virtual environment (venv)..."):
            _run_step(
                [sys.executable, "-m", "venv", str(venv_dir)],
                cwd=project_dir,
                step_label="Virtual environment creation",
            )

        pip_bin = (
            venv_dir / "Scripts" / "pip.exe"
            if os.name == "nt"
            else venv_dir / "bin" / "pip"
        )
        packages = get_install_packages(ordered_features)
        with active_console.status(
            f"[bold cyan]Installing {len(packages)} packages into venv (this may take a moment)..."
        ):
            _run_step(
                [
                    str(pip_bin),
                    "install",
                    "--disable-pip-version-check",
                    *packages,
                ],
                cwd=project_dir,
                step_label="Package installation",
            )
        venv_created = True

    # 3. Optional Git initialization
    git_initialized = False
    if options.init_git and shutil.which("git") and not (project_dir / ".git").exists():
        try:
            _run_step(["git", "init"], cwd=project_dir, step_label="Git initialization")
            git_initialized = True
        except ScaffoldError:
            git_initialized = False

    return ScaffoldResult(
        project_name=project_name,
        project_slug=project_slug,
        project_dir=project_dir,
        features=ordered_features,
        auto_added_features=auto_added,
        created_files=created_files,
        venv_created=venv_created,
        git_initialized=git_initialized,
    )
