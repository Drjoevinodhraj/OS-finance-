from __future__ import annotations

import json
import os
import subprocess
from typing import Any

from src.orchestrator.core.exceptions import NexusConnectionError


class NexusConnector:
    PHP_BINARY = "php"
    NEXUS_SCRIPT: str | None = None

    def __init__(self, php_binary: str | None = None, nexus_script: str | None = None):
        self._php = php_binary or os.environ.get("NEXUS_PHP_BINARY") or "php"
        self._script = nexus_script or os.environ.get("NEXUS_CLI_SCRIPT")

    @classmethod
    def configure(cls, php_binary: str = "php", nexus_script: str = "") -> None:
        cls.PHP_BINARY = php_binary
        cls.NEXUS_SCRIPT = nexus_script

    async def execute(
        cls,
        operation: str,
        params: dict[str, Any],
        context: Any = None,
    ) -> dict[str, Any]:
        script = cls._get_script()
        payload = json.dumps({"operation": operation, "params": params})
        try:
            result = subprocess.run(
                [cls.PHP_BINARY, script, "execute", payload],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                raise NexusConnectionError(
                    f"Nexus CLI error: {result.stderr.strip()}"
                )
            return json.loads(result.stdout)
        except FileNotFoundError:
            raise NexusConnectionError(
                f"PHP binary '{cls.PHP_BINARY}' not found. "
                "Install PHP 8.3+ or set NEXUS_PHP_BINARY env var."
            )
        except json.JSONDecodeError as e:
            raise NexusConnectionError(f"Invalid JSON from nexus: {e}")

    async def compensate(
        cls,
        operation: str,
        context: Any,
    ) -> None:
        script = cls._get_script()
        payload = json.dumps({"operation": operation, "context": str(context)})
        try:
            subprocess.run(
                [cls.PHP_BINARY, script, "compensate", payload],
                capture_output=True,
                text=True,
                timeout=30,
            )
        except FileNotFoundError:
            raise NexusConnectionError(
                f"PHP binary '{cls.PHP_BINARY}' not found during compensation"
            )

    @classmethod
    def _get_script(cls) -> str:
        if cls.NEXUS_SCRIPT:
            return cls.NEXUS_SCRIPT
        raise NexusConnectionError(
            "Nexus CLI script not configured. "
            "Call NexusConnector.configure(nexus_script='/path/to/nexus-cli.php') "
            "or set NEXUS_CLI_SCRIPT env var."
        )

    @classmethod
    async def call(
        cls,
        operation: str,
        params: dict[str, Any],
        context: Any = None,
    ) -> dict[str, Any]:
        instance = cls()
        return await instance.execute(operation, params, context)
