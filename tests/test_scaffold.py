"""Comprehensive test suite for Django Scaffold CLI."""

from __future__ import annotations

import ast
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from typer.testing import CliRunner  # noqa: E402

from django_scaffold import __version__  # noqa: E402
from django_scaffold.cli import app  # noqa: E402
from django_scaffold.features import (  # noqa: E402
    PRESETS,
    build_requirements,
    parse_feature_inputs,
    resolve_features,
)
from django_scaffold.generator import ScaffoldOptions, generate_project  # noqa: E402
from django_scaffold.validators import (  # noqa: E402
    to_project_slug,
    validate_project_name,
    validate_target_directory,
)


class ValidatorTests(unittest.TestCase):
    def test_valid_project_names(self) -> None:
        self.assertEqual(validate_project_name("my_project"), "my_project")
        self.assertEqual(validate_project_name("my-saas-api"), "my-saas-api")
        self.assertEqual(to_project_slug("my-saas-api"), "my_saas_api")

    def test_invalid_project_names_rejected(self) -> None:
        invalid_names = ["", "   ", "123app", "my app", "class", "django", "config", "celery", "test"]
        for bad_name in invalid_names:
            with self.subTest(name=bad_name):
                with self.assertRaises(ValueError):
                    validate_project_name(bad_name)

    def test_non_empty_target_directory_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "existing_app"
            target.mkdir()
            (target / "some_file.txt").write_text("hello", encoding="utf-8")

            with self.assertRaises(ValueError):
                validate_target_directory(target, force=False)

            # Allowed when force=True
            self.assertEqual(validate_target_directory(target, force=True), target)


class FeatureResolutionTests(unittest.TestCase):
    def test_parse_comma_and_repeated_features(self) -> None:
        parsed = parse_feature_inputs(["drf, Celery", "docker", "drf"])
        self.assertEqual(parsed, ["drf", "celery", "docker"])

    def test_dependency_auto_resolution(self) -> None:
        ordered, auto_added = resolve_features(["flower", "nginx"])
        self.assertIn("redis", ordered)
        self.assertIn("celery", ordered)
        self.assertIn("flower", ordered)
        self.assertIn("docker", ordered)
        self.assertIn("nginx", ordered)
        self.assertEqual(set(auto_added), {"redis", "celery", "docker"})

    def test_none_feature_returns_empty(self) -> None:
        ordered, auto_added = resolve_features(["none"])
        self.assertEqual(ordered, [])
        self.assertEqual(auto_added, [])

    def test_unknown_feature_raises(self) -> None:
        with self.assertRaises(ValueError):
            resolve_features(["graphql"])

    def test_requirements_reflect_selected_features(self) -> None:
        minimal_reqs = build_requirements([])
        self.assertIn("Django>=", minimal_reqs)
        self.assertNotIn("djangorestframework", minimal_reqs)

        drf_reqs = build_requirements(["drf"])
        self.assertIn("djangorestframework", drf_reqs)
        self.assertIn("django-cors-headers", drf_reqs)


class GeneratorTests(unittest.TestCase):
    def _assert_all_python_files_parse(self, project_dir: Path) -> None:
        py_files = list(project_dir.rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 8)
        for py_file in py_files:
            source = py_file.read_text(encoding="utf-8")
            try:
                ast.parse(source, filename=str(py_file))
            except SyntaxError as exc:
                self.fail(f"Syntax error in generated file {py_file}: {exc}")

    def test_generate_core_only_without_drf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = generate_project(
                ScaffoldOptions(
                    project_name="bare_project",
                    features=[],
                    base_dir=Path(tmp),
                    skip_venv=True,
                    init_git=False,
                )
            )
            self._assert_all_python_files_parse(result.project_dir)

            base_py = (result.project_dir / "config/settings/base.py").read_text(encoding="utf-8")
            urls_py = (result.project_dir / "config/urls.py").read_text(encoding="utf-8")
            settings_init = (result.project_dir / "config/settings/__init__.py").read_text(
                encoding="utf-8"
            )

            self.assertNotIn("rest_framework", base_py)
            self.assertNotIn("corsheaders", base_py)
            self.assertNotIn("whitenoise", base_py)
            self.assertNotIn("TokenObtainPairView", urls_py)
            self.assertIn("DJANGO_ENV", settings_init)
            self.assertTrue((result.project_dir / "apps/__init__.py").exists())
            self.assertFalse((result.project_dir / "Dockerfile").exists())
            self.assertFalse((result.project_dir / "config/celery.py").exists())

    def test_generate_fullstack_preset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = generate_project(
                ScaffoldOptions(
                    project_name="saas-backend",
                    features=list(PRESETS["fullstack"]),
                    base_dir=Path(tmp),
                    skip_venv=True,
                    init_git=False,
                )
            )
            self._assert_all_python_files_parse(result.project_dir)
            self.assertEqual(result.project_slug, "saas_backend")

            # Verify Celery, Docker, Nginx, and env secrets
            self.assertTrue((result.project_dir / "config/celery.py").exists())
            self.assertTrue((result.project_dir / "Dockerfile").exists())
            self.assertTrue((result.project_dir / "docker-compose.yml").exists())
            self.assertTrue((result.project_dir / ".dockerignore").exists())
            self.assertTrue((result.project_dir / "nginx/default.conf").exists())
            self.assertTrue((result.project_dir / ".gitignore").exists())
            self.assertTrue((result.project_dir / ".env.example").exists())

            compose_yml = (result.project_dir / "docker-compose.yml").read_text(encoding="utf-8")
            self.assertIn("saas_backend_db", compose_yml)
            self.assertIn("celery-beat:", compose_yml)
            self.assertIn("flower:", compose_yml)
            self.assertIn("nginx:", compose_yml)

            env_dev = (result.project_dir / ".env.development").read_text(encoding="utf-8")
            env_prod = (result.project_dir / ".env.production").read_text(encoding="utf-8")
            self.assertNotIn("SECRET_KEY=change-me", env_prod)
            self.assertNotIn("SECRET_KEY=dev-secret-key", env_dev)
            self.assertNotEqual(env_dev, env_prod)


class CliIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runner = CliRunner()

    def test_version_flag(self) -> None:
        res = self.runner.invoke(app, ["--version"])
        self.assertEqual(res.exit_code, 0)
        self.assertIn(__version__, res.stdout)

    def test_list_features_flag(self) -> None:
        res = self.runner.invoke(app, ["--list-features"])
        self.assertEqual(res.exit_code, 0)
        self.assertIn("Django REST Framework", res.stdout)
        self.assertIn("fullstack", res.stdout)

    def test_cli_preset_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = self.runner.invoke(
                app,
                ["orders-api", "--preset", "api", "--skip-venv", "--no-git", "--dir", tmp],
            )
            self.assertEqual(res.exit_code, 0, msg=res.stdout)
            created = Path(tmp) / "orders-api"
            self.assertTrue((created / "manage.py").exists())
            self.assertTrue((created / "Dockerfile").exists())

    def test_cli_interactive_custom_flow_with_celery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Name: shop_api, Preset: 4 (custom)
            # DRF: y, WhiteNoise: y, Pillow: n, Celery: y (auto-adds redis),
            # Beat: y, Flower: n, Docker: y, Nginx: y
            user_input = "shop_api\n4\ny\ny\nn\ny\ny\nn\ny\ny\n"
            res = self.runner.invoke(
                app,
                ["--skip-venv", "--no-git", "--dir", tmp],
                input=user_input,
            )
            self.assertEqual(res.exit_code, 0, msg=res.stdout)
            created = Path(tmp) / "shop_api"
            self.assertTrue((created / "config/celery.py").exists())
            self.assertTrue((created / "nginx/default.conf").exists())
            self.assertIn("redis", res.stdout)

    def test_cli_interactive_custom_flow_without_celery_or_docker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Name: lean_app, Preset: 4 (custom)
            # DRF: n, WhiteNoise: y, Pillow: n, Celery: n (skips Beat/Flower -> asks Redis),
            # Redis: n, Docker: n (skips Nginx)
            user_input = "lean_app\n4\nn\ny\nn\nn\nn\nn\n"
            res = self.runner.invoke(
                app,
                ["--skip-venv", "--no-git", "--dir", tmp],
                input=user_input,
            )
            self.assertEqual(res.exit_code, 0, msg=res.stdout)
            created = Path(tmp) / "lean_app"
            self.assertFalse((created / "config/celery.py").exists())
            self.assertFalse((created / "Dockerfile").exists())

    def test_conflicting_preset_and_features_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = self.runner.invoke(
                app,
                ["myapp", "--preset", "api", "-f", "drf", "--skip-venv", "--dir", tmp],
            )
            self.assertEqual(res.exit_code, 1)


if __name__ == "__main__":
    unittest.main()
