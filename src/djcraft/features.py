"""Feature definitions, presets, dependency resolution, and requirements builder."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FeatureSpec:
    key: str
    label: str
    description: str
    packages: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    default: bool = False


FEATURES: tuple[FeatureSpec, ...] = (
    FeatureSpec(
        key="drf",
        label="Django REST Framework",
        description="REST API + SimpleJWT authentication + CORS headers",
        packages=(
            "djangorestframework>=3.15",
            "django-cors-headers>=4.4",
            "djangorestframework-simplejwt>=5.3",
        ),
        default=True,
    ),
    FeatureSpec(
        key="whitenoise",
        label="WhiteNoise",
        description="Compressed static file serving without external web server",
        packages=("whitenoise>=6.7",),
        default=True,
    ),
    FeatureSpec(
        key="pillow",
        label="Pillow",
        description="Image processing support for Django ImageField",
        packages=("Pillow>=10.4",),
        default=False,
    ),
    FeatureSpec(
        key="redis",
        label="Redis",
        description="Redis cache backend and message broker support",
        packages=("redis>=5.0",),
        default=False,
    ),
    FeatureSpec(
        key="celery",
        label="Celery Worker",
        description="Asynchronous background task processing with result backend",
        packages=(
            "celery>=5.4",
            "django-celery-results>=2.5",
        ),
        requires=("redis",),
        default=False,
    ),
    FeatureSpec(
        key="beat",
        label="Celery Beat",
        description="Database-backed periodic & scheduled Celery tasks",
        packages=("django-celery-beat>=2.7",),
        requires=("celery", "redis"),
        default=False,
    ),
    FeatureSpec(
        key="flower",
        label="Flower",
        description="Real-time web dashboard for monitoring Celery workers",
        packages=("flower>=2.0",),
        requires=("celery", "redis"),
        default=False,
    ),
    FeatureSpec(
        key="docker",
        label="Docker & Compose",
        description="Production Dockerfile, entrypoint, and PostgreSQL Compose stack",
        packages=(),
        default=True,
    ),
    FeatureSpec(
        key="nginx",
        label="Nginx Reverse Proxy",
        description="Nginx container config serving static/media and proxying Gunicorn",
        packages=(),
        requires=("docker",),
        default=False,
    ),
)

FEATURE_MAP: dict[str, FeatureSpec] = {spec.key: spec for spec in FEATURES}
VALID_FEATURE_KEYS: tuple[str, ...] = tuple(FEATURE_MAP.keys())

PRESETS: dict[str, tuple[str, ...]] = {
    "minimal": ("whitenoise",),
    "api": ("drf", "whitenoise", "docker"),
    "fullstack": (
        "drf",
        "whitenoise",
        "pillow",
        "redis",
        "celery",
        "beat",
        "flower",
        "docker",
        "nginx",
    ),
}

PRESET_DESCRIPTIONS: dict[str, str] = {
    "api": "DRF + JWT + CORS + WhiteNoise + Docker & PostgreSQL (Recommended)",
    "fullstack": "Full stack: DRF + Celery + Beat + Flower + Redis + Pillow + Docker + Nginx",
    "minimal": "Lean starter: Split settings + WhiteNoise + SQLite/PostgreSQL env separation",
}

BASE_PACKAGES: tuple[str, ...] = (
    "Django>=5.0,<6.0",
    "python-dotenv>=1.0",
    "psycopg2-binary>=2.9",
    "gunicorn>=22.0",
)


def parse_feature_inputs(raw_features: list[str] | None) -> list[str]:
    """Normalize CLI `-f` values (supports both `-f drf -f docker` and `-f drf,docker`)."""
    if not raw_features:
        return []

    parsed: list[str] = []
    for item in raw_features:
        for token in item.split(","):
            cleaned = token.strip().lower()
            if cleaned and cleaned not in parsed:
                parsed.append(cleaned)
    return parsed


def validate_feature_keys(features: list[str]) -> list[str]:
    """Raise ValueError if any unknown feature key was supplied."""
    if features == ["none"]:
        return []

    unknown = [f for f in features if f not in FEATURE_MAP]
    if unknown:
        valid = ", ".join(VALID_FEATURE_KEYS)
        bad = ", ".join(unknown)
        raise ValueError(f"Unknown feature(s): {bad}. Valid features: {valid} (or 'none').")
    return features


def resolve_features(selected: list[str] | tuple[str, ...]) -> tuple[list[str], list[str]]:
    """Expand feature dependencies and return `(ordered_features, auto_added_features)`."""
    validated = validate_feature_keys(list(selected))
    requested = set(validated)
    resolved = set(validated)

    changed = True
    while changed:
        changed = False
        for key in list(resolved):
            for dep in FEATURE_MAP[key].requires:
                if dep not in resolved:
                    resolved.add(dep)
                    changed = True

    ordered = [spec.key for spec in FEATURES if spec.key in resolved]
    auto_added = [key for key in ordered if key not in requested]
    return ordered, auto_added


def get_install_packages(selected_features: list[str]) -> list[str]:
    """Return ordered, deduplicated pip requirement specifiers for base + selected features."""
    ordered_features, _ = resolve_features(selected_features)
    packages: list[str] = list(BASE_PACKAGES)

    for key in ordered_features:
        for pkg in FEATURE_MAP[key].packages:
            if pkg not in packages:
                packages.append(pkg)

    return packages


def build_requirements(selected_features: list[str]) -> str:
    """Format `requirements.txt` content for the scaffolded Django project."""
    packages = get_install_packages(selected_features)
    return "\n".join(packages) + "\n"
