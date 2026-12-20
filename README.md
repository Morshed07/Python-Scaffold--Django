# 🚀 djcraft

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django 5.x](https://img.shields.io/badge/django-5.x-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

An interactive, `npx`-style CLI tool (`djcraft` / `djs`) to craft **production-ready Django projects** in seconds — complete with split environments, dedicated `apps/` folder, DRF + JWT authentication, Celery + Redis + Flower workers, PostgreSQL, Docker Compose, and Nginx.

---

## ✨ Highlights

- **Global CLI Experience:** Run `djcraft my-api` (or the short alias `djs my-api`) from any folder — just like `npx create-next-app`.
- **Clean Modular `apps/` Structure:** Scaffolds a dedicated `apps/` package out of the box so all custom Django apps stay neatly organized.
- **True Split Settings Architecture:** Separate `base.py`, `development.py` (SQLite), and `production.py` (PostgreSQL + security headers) automatically routed via `DJANGO_ENV`.
- **Smart Interactive `y/n` & Dependency Resolution:** Selecting `flower` or `beat` automatically wires up `celery` and `redis`; selecting `nginx` automatically configures `docker`.
- **Cryptographic Secrets Out of the Box:** Auto-generates unique random `SECRET_KEY` values in `.env.development` and `.env.production` alongside `.env.example` and `.gitignore`.
- **Production Docker Stack:** Multi-service `docker-compose.yml` with PostgreSQL & Redis healthchecks, Gunicorn, Celery worker/beat, Flower dashboard, and Nginx static/media reverse proxy.
- **Built-in Health & Auth Routes:** Ready `/health/` endpoint plus `/api/auth/token/` SimpleJWT endpoints when DRF is enabled.

---

## 📦 Installation & Setup Guide

You can install and use `djcraft` (`djs`) either **globally from GitHub** across your entire machine (just like `npm install -g` / `npx`) or inside a **local virtual environment (`.venv`)**.

---

### 🌍 Part 1 — Global Installation & Management (Direct from GitHub)

Installing globally lets you open any terminal anywhere on your computer and run `djcraft` or `djs` without activating a virtual environment.

#### Method A: Using `pipx` (Recommended — Isolated Global CLI)

1. **Install `pipx`** *(if you don't have it yet)*:
   ```bash
   # macOS
   brew install pipx && pipx ensurepath

   # Windows / Linux
   python -m pip install --user pipx && python -m pipx ensurepath
   ```
   *(Restart your terminal once after running `pipx ensurepath`.)*

2. **Install `djcraft` globally from GitHub:**
   ```bash
   pipx install git+https://github.com/Morshed07/Python-Scaffold--Django.git

   # OR from a locally cloned folder (editable mode so local code edits apply live)
   pipx install -e .
   ```

3. **Manage (Update from GitHub / List / Uninstall):**
   ```bash
   pipx list                     # Check installed CLI binaries (djcraft, djs)
   pipx upgrade djcraft          # Pull & upgrade latest commits from GitHub
   pipx uninstall djcraft        # Remove global CLI tool
   ```

---

#### Method B: Using `uv` (Fastest Global Install & Zero-Install `npx` Style)

```bash
# Zero-install one-liner directly from GitHub (runs without installing, just like npx!)
uvx --from git+https://github.com/Morshed07/Python-Scaffold--Django.git djcraft my-api

# Install globally from GitHub
uv tool install git+https://github.com/Morshed07/Python-Scaffold--Django.git

# OR install globally from a locally cloned folder
uv tool install --editable .

# Upgrade / Uninstall
uv tool upgrade djcraft
uv tool uninstall djcraft
```

---

#### Method C: Using Global `pip` (System or `pyenv` Python)

If you use `pyenv` or want to install directly into your active global Python environment:

```bash
# Directly from GitHub
pip3 install git+https://github.com/Morshed07/Python-Scaffold--Django.git

# OR from inside the cloned repository (editable mode)
pip3 install -e .
```

- **Using `pyenv`?** Run `pyenv rehash` once if `djcraft` / `djs` isn't recognized right away.
- **Using `--user` install (`pip3 install --user .`)?** Make sure `~/.local/bin` (macOS/Linux) or `%APPDATA%\Python\Python3x\Scripts` (Windows) is on your `PATH`.
- **Update from GitHub / Uninstall:**
  ```bash
  pip3 install --upgrade --force-reinstall git+https://github.com/Morshed07/Python-Scaffold--Django.git
  pip3 uninstall djcraft
  ```

---

#### ✅ Verify Global Setup

From any directory (e.g. `cd ~` or `cd ~/Desktop`):

```bash
# Check binary location
which djcraft          # macOS / Linux
where djcraft          # Windows

# Verify CLI works
djcraft --version
djcraft --list-features
```

---

### 🧪 Part 2 — Local Virtual Environment (`.venv`) Installation

Use this approach if you want to keep everything strictly isolated inside the cloned repository or contribute to `djcraft`.

#### 1. Clone the repository
```bash
git clone https://github.com/Morshed07/Python-Scaffold--Django.git
cd Python-Scaffold--Django
```

#### 2. Create a local virtual environment (`.venv`)
```bash
# macOS / Linux
python3 -m venv .venv

# Windows
python -m venv .venv
```

#### 3. Activate the virtual environment
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```

#### 4. Install `djcraft` inside `.venv`
```bash
# Standard editable install (changes in src/ take effect immediately)
pip install -e .

# OR install with testing, linting & PyPI publishing dependencies (pytest, ruff, build, twine)
pip install -e ".[dev]"
```

#### 5. Run from local `.venv`
```bash
# While .venv is active:
djcraft --version
djcraft my-project --dir ~/Desktop   # Use --dir so new projects are created outside this repo!

# Or run directly WITHOUT activating .venv:
./.venv/bin/djcraft                  # macOS / Linux
.venv\Scripts\djcraft.exe            # Windows

# Short alias `djs` and legacy runner also work:
djs
python scaffold.py
```

#### 6. Deactivate `.venv` when finished
```bash
deactivate
```

---

## 🚀 Usage

### Interactive Mode

Launch the interactive wizard from any directory:

```bash
djcraft
# or use the short alias:
djs
```

### One-Command Preset Mode

```bash
# Recommended REST API stack (DRF + JWT + CORS + WhiteNoise + Docker & PostgreSQL)
djcraft my-api --preset api

# Full production async stack (DRF + Celery + Beat + Flower + Redis + Pillow + Docker + Nginx)
djcraft my-saas --preset fullstack

# Lean starter (Split settings + WhiteNoise + env separation)
djcraft my-site --preset minimal
```

### Custom Feature Selection

```bash
# Comma-separated or repeated -f flags (dependencies auto-resolve!)
djcraft billing-service -f drf,celery,docker

# Generate architecture instantly without creating venv / running pip install
djcraft fast-demo --preset fullstack --skip-venv
```

### Inspect Available Features & Presets

```bash
djcraft --list-features
djcraft --help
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
├── apps/
│   └── __init__.py          # Dedicated package for all custom Django apps (e.g. apps.accounts)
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

## 🧪 Testing & Publishing to PyPI

```bash
# Run test suite
python -m unittest discover -s tests -v

# Build distribution (.whl and .tar.gz)
rm -rf dist build
python -m build
twine check dist/*

# Publish to PyPI
twine upload dist/*
```

---

## 📄 License

Released under the [MIT License](LICENSE) by **Morshed Nayeem**.
