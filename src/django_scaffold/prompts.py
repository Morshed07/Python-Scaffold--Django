"""Interactive Rich prompts for project name, presets, and custom feature selection."""

from __future__ import annotations

from pathlib import Path

from rich import box
from rich.console import Console
from rich.prompt import Confirm, Prompt
from rich.table import Table

from django_scaffold.features import (
    PRESET_DESCRIPTIONS,
    PRESETS,
)
from django_scaffold.validators import validate_project_name, validate_target_directory

PRESET_MENU_ORDER: tuple[tuple[str, str], ...] = (
    ("1", "api"),
    ("2", "fullstack"),
    ("3", "minimal"),
    ("4", "custom"),
)


def ask_project_name(
    console: Console,
    base_dir: Path,
    force: bool = False,
) -> str:
    """Prompt interactively until a valid project name and target path are chosen."""
    while True:
        raw_name = Prompt.ask(
            "[bold cyan]?[/bold cyan] Project name",
            default="my_django_app",
            console=console,
        )
        try:
            valid_name = validate_project_name(raw_name)
            target_dir = base_dir.expanduser().resolve() / valid_name
            validate_target_directory(target_dir, force=force)
            return valid_name
        except ValueError as err:
            console.print(f"[bold red]✖[/bold red] {err}")


def ask_features(console: Console) -> list[str]:
    """Prompt user to pick an architecture preset or customize individual features."""
    console.print()
    preset_table = Table(
        title="[bold cyan]Select Project Stack Preset[/bold cyan]",
        box=box.ROUNDED,
        header_style="bold magenta",
        show_lines=False,
    )
    preset_table.add_column("#", style="bold cyan", width=3, justify="right")
    preset_table.add_column("Preset", style="bold white", width=12)
    preset_table.add_column("Included Stack", style="white")

    for idx, key in PRESET_MENU_ORDER:
        if key == "custom":
            desc = "Choose features step-by-step (Y/N prompts)"
        else:
            desc = PRESET_DESCRIPTIONS[key]
        preset_table.add_row(idx, key, desc)

    console.print(preset_table)

    choice_map = {idx: key for idx, key in PRESET_MENU_ORDER}
    choice_map.update({key: key for _, key in PRESET_MENU_ORDER})

    while True:
        raw_choice = (
            Prompt.ask(
                "[bold cyan]?[/bold cyan] Choose preset [dim](1-4 or name)[/dim]",
                default="1",
                console=console,
            )
            .strip()
            .lower()
        )
        if raw_choice in choice_map:
            selected_preset = choice_map[raw_choice]
            break
        console.print(
            "[bold red]✖[/bold red] Enter 1, 2, 3, 4 or a preset name (api, fullstack, minimal, custom)."
        )

    if selected_preset != "custom":
        return list(PRESETS[selected_preset])

    return _ask_custom_features(console)


def _ask_custom_features(console: Console) -> list[str]:
    """Prompt step-by-step with smart dependency-aware Y/N questions."""
    console.print(
        "\n[bold cyan]Customize Project Features[/bold cyan] "
        "[dim](y/n — press Enter to accept default)[/dim]\n"
    )
    chosen: list[str] = []

    if Confirm.ask(
        "  [bold cyan]?[/bold cyan] Include [bold]Django REST Framework[/bold] [dim](SimpleJWT + CORS)[/dim]",
        default=True,
        console=console,
    ):
        chosen.append("drf")

    if Confirm.ask(
        "  [bold cyan]?[/bold cyan] Include [bold]WhiteNoise[/bold] [dim](compressed static files)[/dim]",
        default=True,
        console=console,
    ):
        chosen.append("whitenoise")

    if Confirm.ask(
        "  [bold cyan]?[/bold cyan] Include [bold]Pillow[/bold] [dim](ImageField image processing)[/dim]",
        default=False,
        console=console,
    ):
        chosen.append("pillow")

    if Confirm.ask(
        "  [bold cyan]?[/bold cyan] Include [bold]Celery[/bold] [dim](async background task worker)[/dim]",
        default=False,
        console=console,
    ):
        chosen.extend(["redis", "celery"])
        console.print(
            "    [dim cyan]↳ Redis automatically enabled (required for Celery broker)[/dim cyan]"
        )

        if Confirm.ask(
            "    [bold cyan]?[/bold cyan] Include [bold]Celery Beat[/bold] [dim](periodic scheduled tasks)[/dim]",
            default=False,
            console=console,
        ):
            chosen.append("beat")

        if Confirm.ask(
            "    [bold cyan]?[/bold cyan] Include [bold]Flower[/bold] [dim](Celery monitoring web UI)[/dim]",
            default=False,
            console=console,
        ):
            chosen.append("flower")
    else:
        if Confirm.ask(
            "  [bold cyan]?[/bold cyan] Include [bold]Redis[/bold] [dim](cache backend)[/dim]",
            default=False,
            console=console,
        ):
            chosen.append("redis")

    if Confirm.ask(
        "  [bold cyan]?[/bold cyan] Include [bold]Docker & PostgreSQL[/bold] [dim](Dockerfile + Compose stack)[/dim]",
        default=True,
        console=console,
    ):
        chosen.append("docker")

        if Confirm.ask(
            "    [bold cyan]?[/bold cyan] Include [bold]Nginx[/bold] [dim](reverse proxy + static/media serving)[/dim]",
            default=False,
            console=console,
        ):
            chosen.append("nginx")

    return chosen
