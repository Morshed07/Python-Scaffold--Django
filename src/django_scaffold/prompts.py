"""Interactive Rich prompts for project name, presets, and custom feature selection."""

from __future__ import annotations

from pathlib import Path

from rich import box
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table

from django_scaffold.features import (
    FEATURE_MAP,
    FEATURES,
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
            desc = "Pick individual features (DRF, Celery, Redis, Docker, Nginx, ...)"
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
        console.print("[bold red]✖[/bold red] Enter 1, 2, 3, 4 or a preset name (api, fullstack, minimal, custom).")

    if selected_preset != "custom":
        return list(PRESETS[selected_preset])

    return _ask_custom_features(console)


def _ask_custom_features(console: Console) -> list[str]:
    """Display numbered feature catalog and parse user selection."""
    console.print()
    feature_table = Table(
        title="[bold cyan]Available Features[/bold cyan]",
        box=box.ROUNDED,
        header_style="bold magenta",
    )
    feature_table.add_column("#", style="bold cyan", width=3, justify="right")
    feature_table.add_column("Key", style="bold green", width=12)
    feature_table.add_column("Feature", style="bold white", width=22)
    feature_table.add_column("Description", style="white")

    default_numbers: list[str] = []
    index_to_key: dict[str, str] = {}

    for idx, spec in enumerate(FEATURES, start=1):
        idx_str = str(idx)
        index_to_key[idx_str] = spec.key
        if spec.default:
            default_numbers.append(idx_str)

        dep_note = f" [dim](requires {', '.join(spec.requires)})[/dim]" if spec.requires else ""
        feature_table.add_row(idx_str, spec.key, spec.label, f"{spec.description}{dep_note}")

    console.print(feature_table)
    console.print(
        "[dim]Tip: Enter numbers or keys separated by commas (e.g. [bold]1,2,5,8[/bold]), "
        "[bold]all[/bold], or [bold]none[/bold].[/dim]"
    )

    default_str = ",".join(default_numbers)
    while True:
        raw = (
            Prompt.ask(
                "[bold cyan]?[/bold cyan] Select features",
                default=default_str,
                console=console,
            )
            .strip()
            .lower()
        )

        if not raw or raw == "none":
            return []
        if raw == "all":
            return [spec.key for spec in FEATURES]

        chosen: list[str] = []
        invalid: list[str] = []

        for token in raw.split(","):
            item = token.strip()
            if not item:
                continue
            if item in index_to_key:
                key = index_to_key[item]
            elif item in FEATURE_MAP:
                key = item
            else:
                invalid.append(item)
                continue

            if key not in chosen:
                chosen.append(key)

        if not invalid:
            return chosen

        console.print(
            f"[bold red]✖[/bold red] Unknown selection: {', '.join(invalid)}. "
            f"Use numbers 1-{len(FEATURES)}, feature keys, 'all', or 'none'."
        )
