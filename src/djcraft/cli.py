"""Typer CLI entrypoint for `djcraft` (and aliases `djs`, `django-scaffold`)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

import typer
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from djcraft import __version__
from djcraft.features import (
    FEATURES,
    PRESET_DESCRIPTIONS,
    PRESETS,
    parse_feature_inputs,
    validate_feature_keys,
)
from djcraft.generator import (
    ScaffoldError,
    ScaffoldOptions,
    ScaffoldResult,
    generate_project,
)
from djcraft.prompts import ask_features, ask_project_name
from djcraft.validators import validate_project_name, validate_target_directory

import utils.transport
import utils.session
app = typer.Typer(
    name="djcraft",
    help="Craft production-ready Django projects with split settings, DRF, Celery, Redis, Docker & Nginx.",
    add_completion=False,
    no_args_is_help=False,
    rich_markup_mode="rich",
)

console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"[bold cyan]djcraft[/bold cyan] version [bold green]{__version__}[/bold green]")
        raise typer.Exit()


def _list_features_callback(value: bool) -> None:
    if not value:
        return

    table = Table(
        title=f"[bold cyan]djcraft v{__version__} — Features & Presets[/bold cyan]",
        box=box.ROUNDED,
        header_style="bold magenta",
    )
    table.add_column("Key", style="bold green")
    table.add_column("Name", style="bold white")
    table.add_column("Dependencies", style="yellow")
    table.add_column("Description", style="white")

    for spec in FEATURES:
        deps = ", ".join(spec.requires) if spec.requires else "-"
        table.add_row(spec.key, spec.label, deps, spec.description)

    console.print(table)
    console.print("\n[bold magenta]Presets (--preset / -p):[/bold magenta]")
    for preset_name, desc in PRESET_DESCRIPTIONS.items():
        keys = ", ".join(PRESETS[preset_name])
        console.print(f"  • [bold cyan]{preset_name:<10}[/bold cyan] {desc} [dim]({keys})[/dim]")
    raise typer.Exit()


def _print_banner() -> None:
    banner = (
        f"[bold cyan]🚀 djcraft[/bold cyan] [dim]v{__version__}[/dim]\n"
        "[white]Craft production-ready Django projects with split environments, async workers & Docker[/white]"
    )
    console.print(Panel(banner, border_style="cyan", box=box.ROUNDED, expand=False))


def _print_summary(result: ScaffoldResult, base_dir: Path) -> None:
    if result.auto_added_features:
        added = ", ".join(result.auto_added_features)
        console.print(
            f"[yellow]ℹ Auto-enabled required dependencies:[/yellow] [bold]{added}[/bold]"
        )

    features_display = ", ".join(result.features) if result.features else "core only (no optional features)"
    activate_cmd = (
        "venv\\Scripts\\activate"
        if os.name == "nt"
        else "source venv/bin/activate"
    )

    try:
        rel_path = result.project_dir.relative_to(Path.cwd().resolve())
        cd_target = str(rel_path)
    except ValueError:
        cd_target = str(result.project_dir)

    lines = [
        f"[bold green]✅ Project created:[/bold green] [bold white]{result.project_dir}[/bold white]",
        f"[bold cyan]📦 Enabled stack:[/bold cyan]  {features_display}",
        f"[bold cyan]📄 Files created:[/bold cyan]  {len(result.created_files)} files"
        + ("  •  [green]venv ready[/green]" if result.venv_created else "  •  [yellow]venv skipped[/yellow]")
        + ("  •  [green]git initialized[/green]" if result.git_initialized else ""),
        "",
        "[bold yellow]Next steps (Local Development):[/bold yellow]",
        f"  [cyan]cd {cd_target}[/cyan]",
    ]

    if result.venv_created:
        lines.append(f"  [cyan]{activate_cmd}[/cyan]")
    else:
        lines.extend(
            [
                "  [cyan]python -m venv venv[/cyan]",
                f"  [cyan]{activate_cmd}[/cyan]",
                "  [cyan]pip install -r requirements.txt[/cyan]",
            ]
        )

    lines.extend(
        [
            "  [cyan]python manage.py migrate[/cyan]",
            "  [cyan]python manage.py runserver[/cyan]",
        ]
    )

    if "docker" in result.features:
        url = "http://localhost" if "nginx" in result.features else "http://localhost:8000"
        lines.extend(
            [
                "",
                "[bold yellow]Or launch full production stack with Docker:[/bold yellow]",
                "  [cyan]docker compose up --build -d[/cyan]",
                f"  [dim]App: {url}/health/[/dim]"
                + ("  [dim]|  Flower: http://localhost:5555[/dim]" if "flower" in result.features else ""),
            ]
        )

    lines.extend(["", "[dim]Crafted with ❤️ by Morshed Nayeem[/dim]"])

    console.print()
    console.print(
        Panel(
            "\n".join(lines),
            title="[bold green]Scaffold Complete[/bold green]",
            border_style="green",
            box=box.ROUNDED,
            expand=False,
        )
    )


@app.command()
def main(
    name: Annotated[
        str | None,
        typer.Argument(
            help="Name of the Django project directory to create (e.g. my-api).",
            show_default=False,
        ),
    ] = None,
    preset: Annotated[
        str | None,
        typer.Option(
            "--preset",
            "-p",
            help="Stack preset: 'api', 'fullstack', or 'minimal'.",
        ),
    ] = None,
    features: Annotated[
        list[str] | None,
        typer.Option(
            "--features",
            "-f",
            help="Features to enable (repeatable or comma-separated, e.g. -f drf,celery,docker or -f none).",
        ),
    ] = None,
    directory: Annotated[
        Path,
        typer.Option(
            "--dir",
            "-d",
            help="Parent directory where the project folder will be created.",
        ),
    ] = Path("."),
    skip_venv: Annotated[
        bool,
        typer.Option(
            "--skip-venv",
            help="Generate project files without creating a virtualenv or installing packages.",
        ),
    ] = False,
    git: Annotated[
        bool,
        typer.Option(
            "--git/--no-git",
            help="Initialize a Git repository inside the generated project.",
        ),
    ] = True,
    force: Annotated[
        bool,
        typer.Option(
            "--force",
            help="Allow generating files into an existing non-empty directory.",
        ),
    ] = False,
    no_input: Annotated[
        bool,
        typer.Option(
            "--no-input",
            help="Run non-interactively (defaults to --preset api when no preset/features given).",
        ),
    ] = False,
    list_features: Annotated[
        bool,
        typer.Option(
            "--list-features",
            callback=_list_features_callback,
            is_eager=True,
            help="Show all available features and presets, then exit.",
        ),
    ] = False,
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-v",
            callback=_version_callback,
            is_eager=True,
            help="Show CLI version and exit.",
        ),
    ] = False,
) -> None:
    """Create a new production-ready Django project."""
    _print_banner()

    try:
        if preset and features:
            raise ValueError("Cannot combine --preset and --features. Please pass one or the other.")

        resolved_preset: str | None = None
        if preset:
            normalized_preset = preset.strip().lower()
            if normalized_preset not in PRESETS:
                valid_presets = ", ".join(PRESETS.keys())
                raise ValueError(f"Unknown preset '{preset}'. Valid presets: {valid_presets}.")
            resolved_preset = normalized_preset

        parsed_features: list[str] | None = None
        if features is not None:
            parsed_features = validate_feature_keys(parse_feature_inputs(features))

        # 1. Resolve project name
        if name:
            project_name = validate_project_name(name)
            target_dir = directory.expanduser().resolve() / project_name
            validate_target_directory(target_dir, force=force)
        elif no_input:
            raise ValueError("Project NAME argument is required when running with --no-input.")
        else:
            project_name = ask_project_name(console=console, base_dir=directory, force=force)

        # 2. Resolve features
        if resolved_preset is not None:
            selected_features = list(PRESETS[resolved_preset])
        elif parsed_features is not None:
            selected_features = parsed_features
        elif no_input:
            selected_features = list(PRESETS["api"])
        else:
            selected_features = ask_features(console=console)

        # 3. Execute generation
        result = generate_project(
            ScaffoldOptions(
                project_name=project_name,
                features=selected_features,
                base_dir=directory,
                skip_venv=skip_venv,
                init_git=git,
                force=force,
            ),
            console=console,
        )
        _print_summary(result, base_dir=directory)

    except (ValueError, ScaffoldError) as err:
        console.print(f"\n[bold red]✖ Error:[/bold red] {err}")
        raise typer.Exit(code=1) from err
    except KeyboardInterrupt as err:
        console.print("\n[yellow]Aborted by user.[/yellow]")
        raise typer.Exit(code=130) from err


def run() -> None:
    """Console script entrypoint."""
    app()


if __name__ == "__main__":
    run()
