"""Small helpers for reading settings from environment variables (D15)."""

import os

from django.core.exceptions import ImproperlyConfigured

TRUTHY = {"true", "1"}


def env_bool(name: str, default: bool = False) -> bool:
    """Only "true"/"1" (any case) are true. Unset uses ``default``; anything else is false."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in TRUTHY


def env_list(name: str, default: list[str]) -> list[str]:
    """Comma-separated list with whitespace trimmed and empty items dropped."""
    value = os.environ.get(name)
    if value is None:
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(
            f"The {name} environment variable is required. Copy .env.example to .env, "
            f"set {name}, and run commands with `uv run --env-file .env ...`."
        )
    return value
