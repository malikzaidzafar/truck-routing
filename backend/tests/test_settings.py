"""Settings fail fast on a missing secret or host, outside local debug mode."""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def _import_settings(**env: str) -> subprocess.CompletedProcess[str]:
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("DJANGO_", "RENDER_"))}
    return subprocess.run(
        [sys.executable, "-c", "import config.settings"],
        cwd=BACKEND,
        env={**clean, **env},
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_without_secret_refuses_to_start() -> None:
    result = _import_settings(DJANGO_ALLOWED_HOSTS="example.com")
    assert "DJANGO_SECRET_KEY is required" in result.stderr


def test_production_without_hosts_refuses_to_start() -> None:
    result = _import_settings(DJANGO_SECRET_KEY="s")
    assert "DJANGO_ALLOWED_HOSTS is required" in result.stderr


def test_render_hostname_counts_as_an_allowed_host() -> None:
    result = _import_settings(DJANGO_SECRET_KEY="s", RENDER_EXTERNAL_HOSTNAME="api.onrender.com")
    assert result.returncode == 0, result.stderr


def test_debug_runs_without_secret_or_hosts() -> None:
    result = _import_settings(DJANGO_DEBUG="1")
    assert result.returncode == 0, result.stderr
