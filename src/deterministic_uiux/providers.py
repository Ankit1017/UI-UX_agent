"""Provider adapters for Codex CLI and Groq."""

from __future__ import annotations

import json
import os
import subprocess
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import request
from urllib.error import HTTPError, URLError

from .models import AgentContext, ProviderConfig, ProviderExecution


class ProviderError(RuntimeError):
    """Provider invocation failed."""

    def __init__(self, message: str, execution: ProviderExecution | None = None) -> None:
        super().__init__(message)
        self.execution = execution


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _render_command_args(command_args: list[str], model: str) -> list[str]:
    return [arg.replace("{model}", model) for arg in command_args]


class BaseProvider(ABC):
    """Common interface for agent providers."""

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abstractmethod
    def generate(self, context: AgentContext) -> tuple[str, dict[str, Any], ProviderExecution]:
        raise NotImplementedError


class CodexCliProvider(BaseProvider):
    """Shell out to a configured Codex-compatible CLI executable."""

    def generate(self, context: AgentContext) -> tuple[str, dict[str, Any], ProviderExecution]:
        executable_raw = self.config.executable_path.strip()
        executable = Path(executable_raw) if executable_raw else None
        if executable is None or not executable.exists() or not executable.is_file():
            now = _utc_now()
            execution = ProviderExecution(
                schema_version=context.schema_version,
                stage="provider-run",
                provider=self.config.provider,
                model=self.config.model,
                mode="cli",
                executable_path=self.config.executable_path,
                api_base_url="",
                timeout_seconds=self.config.timeout_seconds,
                command=[self.config.executable_path] if self.config.executable_path else [],
                started_at=now,
                finished_at=now,
                duration_ms=0,
                success=False,
                exit_code=None,
                http_status=None,
                error=f"Codex executable not found: {self.config.executable_path}",
                stderr="",
            )
            raise ProviderError(f"Codex executable not found: {self.config.executable_path}", execution)

        command = [str(executable), *_render_command_args(self.config.command_args, self.config.model)]
        started_at = _utc_now()
        started = time.perf_counter()
        completed = subprocess.run(
            command,
            input=context.prepared_prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=self.config.timeout_seconds,
            check=False,
        )
        finished_at = _utc_now()
        duration_ms = int((time.perf_counter() - started) * 1000)
        success = completed.returncode == 0
        execution = ProviderExecution(
            schema_version=context.schema_version,
            stage="provider-run",
            provider=self.config.provider,
            model=self.config.model,
            mode="cli",
            executable_path=self.config.executable_path,
            api_base_url="",
            timeout_seconds=self.config.timeout_seconds,
            command=command,
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            success=success,
            exit_code=completed.returncode,
            http_status=None,
            error="" if success else "Codex CLI returned non-zero exit code",
            stderr=completed.stderr.strip(),
        )
        if not success:
            raise ProviderError(completed.stderr.strip() or "Codex CLI execution failed", execution)
        return completed.stdout.strip(), {"stdout_length": len(completed.stdout)}, execution


class GroqApiProvider(BaseProvider):
    """Call Groq directly through its chat-completions compatible API."""

    def generate(self, context: AgentContext) -> tuple[str, dict[str, Any], ProviderExecution]:
        api_key = os.environ.get(self.config.api_key_env, "")
        if not api_key:
            now = _utc_now()
            execution = ProviderExecution(
                schema_version=context.schema_version,
                stage="provider-run",
                provider=self.config.provider,
                model=self.config.model,
                mode="api",
                executable_path="",
                api_base_url=self.config.api_base_url,
                timeout_seconds=self.config.timeout_seconds,
                command=[],
                started_at=now,
                finished_at=now,
                duration_ms=0,
                success=False,
                exit_code=None,
                http_status=None,
                error=f"Missing required environment variable: {self.config.api_key_env}",
                stderr="",
            )
            raise ProviderError(f"Missing required environment variable: {self.config.api_key_env}", execution)

        payload = {
            "model": self.config.model,
            "messages": context.messages,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        body = json.dumps(payload).encode("utf-8")
        req = request.Request(
            self.config.api_base_url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )

        started_at = _utc_now()
        started = time.perf_counter()
        try:
            with request.urlopen(req, timeout=self.config.timeout_seconds) as response:
                raw_bytes = response.read()
                status = response.getcode()
        except HTTPError as exc:
            finished_at = _utc_now()
            duration_ms = int((time.perf_counter() - started) * 1000)
            execution = ProviderExecution(
                schema_version=context.schema_version,
                stage="provider-run",
                provider=self.config.provider,
                model=self.config.model,
                mode="api",
                executable_path="",
                api_base_url=self.config.api_base_url,
                timeout_seconds=self.config.timeout_seconds,
                command=[],
                started_at=started_at,
                finished_at=finished_at,
                duration_ms=duration_ms,
                success=False,
                exit_code=None,
                http_status=exc.code,
                error=f"Groq HTTP error {exc.code}: {exc.reason}",
                stderr="",
            )
            raise ProviderError(f"Groq HTTP error {exc.code}: {exc.reason}", execution) from exc
        except URLError as exc:
            finished_at = _utc_now()
            duration_ms = int((time.perf_counter() - started) * 1000)
            execution = ProviderExecution(
                schema_version=context.schema_version,
                stage="provider-run",
                provider=self.config.provider,
                model=self.config.model,
                mode="api",
                executable_path="",
                api_base_url=self.config.api_base_url,
                timeout_seconds=self.config.timeout_seconds,
                command=[],
                started_at=started_at,
                finished_at=finished_at,
                duration_ms=duration_ms,
                success=False,
                exit_code=None,
                http_status=None,
                error=f"Groq connection error: {exc.reason}",
                stderr="",
            )
            raise ProviderError(f"Groq connection error: {exc.reason}", execution) from exc

        finished_at = _utc_now()
        duration_ms = int((time.perf_counter() - started) * 1000)
        raw_text = raw_bytes.decode("utf-8")
        data = json.loads(raw_text)
        content = data["choices"][0]["message"]["content"].strip()
        execution = ProviderExecution(
            schema_version=context.schema_version,
            stage="provider-run",
            provider=self.config.provider,
            model=self.config.model,
            mode="api",
            executable_path="",
            api_base_url=self.config.api_base_url,
            timeout_seconds=self.config.timeout_seconds,
            command=[],
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            success=True,
            exit_code=None,
            http_status=status,
            error="",
            stderr="",
        )
        return content, {"http_status": status, "usage": data.get("usage", {})}, execution


def get_provider(config: ProviderConfig) -> BaseProvider:
    if config.provider == "codex":
        return CodexCliProvider(config)
    if config.provider == "groq":
        return GroqApiProvider(config)
    raise ValueError(f"Unsupported provider: {config.provider}")
