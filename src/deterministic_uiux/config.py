"""Configuration resolution for provider-backed agent commands."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .models import ProviderConfig

DEFAULT_GROQ_API_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
DEFAULT_TIMEOUT_SECONDS = 60


def find_config_path(explicit_path: str | None = None) -> Path:
    if explicit_path:
        return Path(explicit_path).resolve()

    cwd_path = Path.cwd() / "deterministic-uiux.config.json"
    if cwd_path.exists():
        return cwd_path

    repo_path = Path(__file__).resolve().parents[2] / "deterministic-uiux.config.json"
    return repo_path


def load_local_config(explicit_path: str | None = None) -> tuple[Path, dict[str, Any]]:
    path = find_config_path(explicit_path)
    if not path.exists():
        return path, {"providers": {}}
    return path, json.loads(path.read_text(encoding="utf-8"))


def _provider_defaults(provider: str) -> dict[str, Any]:
    if provider == "codex":
        return {
            "model": "gpt-5.4",
            "timeout_seconds": DEFAULT_TIMEOUT_SECONDS,
            "path": "",
            "args": ["--model", "{model}"],
        }
    if provider == "groq":
        return {
            "model": DEFAULT_GROQ_MODEL,
            "timeout_seconds": DEFAULT_TIMEOUT_SECONDS,
            "api_base_url": DEFAULT_GROQ_API_BASE_URL,
            "args": [],
        }
    raise ValueError(f"Unknown provider: {provider}")


def _config_value(cli_value: Any, env_name: str | None, config_value: Any, default_value: Any) -> Any:
    if cli_value not in (None, "", []):
        return cli_value
    if env_name and os.environ.get(env_name) not in (None, ""):
        return os.environ[env_name]
    if config_value not in (None, "", []):
        return config_value
    return default_value


def resolve_provider_config(provider: str, args: Any) -> ProviderConfig:
    config_path, local_config = load_local_config(getattr(args, "config", None))
    providers_cfg = local_config.get("providers", {})
    provider_cfg = providers_cfg.get(provider, {})
    defaults = _provider_defaults(provider)

    if provider == "codex":
        executable_path = _config_value(
            getattr(args, "codex_path", None),
            "DETERMINISTIC_UIUX_CODEX_PATH",
            provider_cfg.get("path"),
            defaults["path"],
        )
        model = _config_value(
            getattr(args, "model", None),
            "DETERMINISTIC_UIUX_CODEX_MODEL",
            provider_cfg.get("model"),
            defaults["model"],
        )
        timeout_seconds = int(
            _config_value(
                getattr(args, "timeout", None),
                "DETERMINISTIC_UIUX_CODEX_TIMEOUT",
                provider_cfg.get("timeout_seconds"),
                defaults["timeout_seconds"],
            )
        )
        command_args = provider_cfg.get("args", defaults["args"])
        return ProviderConfig(
            provider="codex",
            model=model,
            timeout_seconds=timeout_seconds,
            config_path=str(config_path),
            executable_path=str(executable_path),
            command_args=list(command_args),
            api_base_url="",
            api_key_env="",
        )

    model = _config_value(
        getattr(args, "model", None),
        "DETERMINISTIC_UIUX_GROQ_MODEL",
        provider_cfg.get("model"),
        defaults["model"],
    )
    timeout_seconds = int(
        _config_value(
            getattr(args, "timeout", None),
            "DETERMINISTIC_UIUX_GROQ_TIMEOUT",
            provider_cfg.get("timeout_seconds"),
            defaults["timeout_seconds"],
        )
    )
    api_base_url = _config_value(
        getattr(args, "groq_base_url", None),
        "DETERMINISTIC_UIUX_GROQ_BASE_URL",
        provider_cfg.get("api_base_url"),
        defaults["api_base_url"],
    )
    return ProviderConfig(
        provider="groq",
        model=str(model),
        timeout_seconds=timeout_seconds,
        config_path=str(config_path),
        executable_path="",
        command_args=[],
        api_base_url=str(api_base_url),
        api_key_env="GROQ_API_KEY",
    )


def validate_provider_config(config: ProviderConfig) -> dict[str, Any]:
    if config.provider == "codex":
        executable = Path(config.executable_path) if config.executable_path else None
        exists = bool(executable and executable.exists())
        executable_ok = bool(executable and executable.is_file())
        return {
            "provider": config.provider,
            "model": config.model,
            "config_path": config.config_path,
            "available": exists and executable_ok,
            "details": {
                "executable_path": config.executable_path,
                "exists": exists,
                "is_file": executable_ok,
                "timeout_seconds": config.timeout_seconds,
                "command_args": config.command_args,
            },
        }

    key_present = bool(os.environ.get(config.api_key_env))
    return {
        "provider": config.provider,
        "model": config.model,
        "config_path": config.config_path,
        "available": key_present and bool(config.api_base_url),
        "details": {
            "api_base_url": config.api_base_url,
            "api_key_env": config.api_key_env,
            "api_key_present": key_present,
            "timeout_seconds": config.timeout_seconds,
        },
    }
