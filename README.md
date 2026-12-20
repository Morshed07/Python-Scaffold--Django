# 🚀 Django Scaffold CLI

[![CI](https://github.com/Morshed07/Python-Scaffold--Django/actions/workflows/ci.yml/badge.svg)](https://github.com/Morshed07/Python-Scaffold--Django/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django 5.x](https://img.shields.io/badge/django-5.x-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

An interactive, `npx`-style CLI tool (`django-scaffold` / `djs`) to bootstrap **production-ready Django projects** in seconds — complete with split environments, DRF + JWT authentication, Celery + Redis + Flower workers, PostgreSQL, Docker Compose, and Nginx.

---

## ✨ Highlights

- **Global CLI Experience:** Run `django-scaffold my-api` or the short alias `djs my-api` from any folder — just like `npx create-next-app`.
- **True Split Settings Architecture:** Separate `base.py`, `development.py` (SQLite), and `production.py` (PostgreSQL + security headers) automatically routed via `DJANGO_ENV`.
- **Smart Feature Dependency Resolution:** Selecting `flower` or `beat` automatically wires up `celery` and `redis`; selecting `nginx` automatically configures `docker`.
- **Cryptographic Secrets Out of the Box:** Auto-generates unique random `SECRET_KEY` values in `.env.development` and `.env.production` alongside `.env.example` and `.gitignore`.
- **Production Docker Stack:** Multi-service `docker-compose.yml` with PostgreSQL & Redis healthchecks, Gunicorn, Celery worker/beat, Flower dashboard, and Nginx static/media reverse proxy.
- **Built-in Health & Auth Routes:** Ready `/health/` endpoint plus `/api/auth/token/` SimpleJWT endpoints when DRF is enabled.

---

## 📦 Installation (Use Like `npm install -g` / `npx`)

### Option 1 — Install Globally as an Isolated CLI Tool (Recommended)

Using **[pipx](https://pipx.pypa.io/)** or **[uv](https://docs.astral.sh/uv/)**:

```bash
# Install directly from GitHub right now
pipx install git+https://github.com/Morshed07/Python-Scaffold--Django.git

# Or with uv
uv tool install git+https://github.com/Morshed07/Python-Scaffold--Django.git
```

*(Once published on PyPI, you can also run `pipx install django-scaffold-cli` or `uv tool install django-scaffold-cli`.)*

### Option 2 — Zero-Install One-Liner (Like `npx`)

```bash
uvx --from git+https://github.com/Morshed07/Python-Scaffold--Django.git django-scaffold my-api
```

### Option 3 — Local Editable Install (For Contributors)

```bash
git clone https://github.com/Morshed07/Python-Scaffold--Django.git
cd Python-Scaffold--Django
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

---

## 🚀 Usage

### Interactive Mode

Launch the interactive wizard from any directory:

```bash
django-scaffold
# or use the short alias:
djs
```

### One-Command Preset Mode

```bash
# Recommended REST API stack (DRF + JWT + CORS + WhiteNoise + Docker & PostgreSQL)
djs my-api --preset api

# Full production async stack (DRF + Celery + Beat + Flower + Redis + Pillow + Docker + Nginx)
djs my-saas --preset fullstack

# Lean starter (Split settings + WhiteNoise + env separation)
djs my-site --preset minimal
```

### Custom Feature Selection

```bash
# Comma-separated or repeated -f flags (dependencies auto-resolve!)
djs billing-service -f drf,celery,docker

# Generate architecture instantly without creating venv / running pip install
djs fast-demo --preset fullstack --skip-venv
```

### Inspect Available Features & Presets

```bash
djs --list-features
djs --help
```

---

## 🧩 Stack Presets & Features

| Feature Key | Included Packages / Config | Auto-Dependencies | Description |
| :--- | :--- | :--- | :--- |
| `drf` | `djangorestframework`, `django-cors-headers`, `djangorestframework-simplejwt` | — | REST API, CORS config, and `/api/auth/token/` JWT endpoints |
| `whitenoise` | `whitenoise` | — | Compressed manifest static file serving |
| `pillow` | `Pillow` | — | Image processing for Django `ImageField` |
| `redis` | `redis` | — | Django Redis `CACHES` backend & broker support |
| `celery` | `celery`, `django-celery-results`, `config/celery.py` | `redis` | Background task queue wired into `config/__init__.py` |
| `beat` | `django-celery-beat` | `celery`, `redis` | Database-backed periodic task scheduler |
| `flower` | `flower` | `celery`, `redis` | Celery monitoring web UI on port `5555` |
| `docker` | `Dockerfile`, `docker-compose.yml`, `entrypoint.sh`, `.dockerignore` | — | Production Gunicorn + PostgreSQL 16 Compose stack with healthchecks |
| `nginx` | `nginx/default.conf` + Compose service | `docker` | Nginx reverse proxy serving `/static/` & `/media/` on port `80` |

---

## ⚙️ CLI Options Reference

| Option | Short | Description |
| :--- | :--- | :--- |
| `--preset <name>` | `-p` | Choose `api`, `fullstack`, or `minimal` |
| `--features <keys>` | `-f` | Enable specific features (e.g. `-f drf,celery,docker` or `-f none`) |
| `--dir <path>` | `-d` | Parent directory where the project folder is created (default: `.`) |
| `--skip-venv` | — | Scaffold all files instantly without creating `venv/` or running `pip` |
| `--git / --no-git` | — | Initialize a Git repository inside the generated project (default: `--git`) |
| `--force` | — | Allow scaffolding into an existing non-empty folder |
| `--no-input` | — | Non-interactive mode for scripts/CI (defaults to `--preset api`) |
| `--list-features` | — | Display feature & preset catalog and exit |
| `--version` | `-v` | Show CLI version and exit |

---

## 🏗️ Generated Project Architecture

```text
my-saas/
├── config/
│   ├── __init__.py          # Exports celery_app when Celery is enabled
│   ├── asgi.py
│   ├── celery.py            # Auto-generated when Celery is enabled
│   ├── urls.py              # Includes /health/ + optional /api/auth/token/ JWT routes
│   ├── wsgi.py
│   └── settings/
│       ├── __init__.py      # Dynamic router via DJANGO_ENV (development | production)
│       ├── base.py          # Shared apps, middleware, static/media, DRF/Redis/Celery config
│       ├── development.py   # Loads .env.development, DEBUG=True, SQLite
│       └── production.py    # Loads .env.production, PostgreSQL, security headers
├── nginx/
│   └── default.conf         # Reverse proxy + static/media serving (when Nginx is enabled)
├── templates/
├── .dockerignore
├── .env.development         # Auto-generated cryptographic SECRET_KEY
├── .env.production          # Auto-generated cryptographic SECRET_KEY + Postgres/Redis vars
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml       # Healthcheck-orchestrated Postgres, Redis, Web, Celery, Beat, Flower, Nginx
├── entrypoint.sh            # Runs migrate & collectstatic before starting Gunicorn
├── manage.py
├── README.md
└── requirements.txt
```

---

## 🧪 Development & Testing

```bash
# Run the full test suite
python -m unittest discover -s tests -v
# or with pytest
pytest -v

# Lint
ruff check src tests
```

---

## 📄 License

Released under the [MIT License](LICENSE) by **Morshed Nayeem**.
