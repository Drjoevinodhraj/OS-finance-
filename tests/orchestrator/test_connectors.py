import os
import shutil

import pytest

from src.orchestrator.connectors.nexus import NexusConnector
from src.orchestrator.core.exceptions import NexusConnectionError


_has_php = shutil.which("php") is not None


class TestNexusConnectorConfigure:
    def test_default_php_binary_is_php(self):
        nc = NexusConnector()
        assert nc._php == "php"

    def test_custom_php_binary(self):
        nc = NexusConnector(php_binary="/usr/local/bin/php8.3")
        assert nc._php == "/usr/local/bin/php8.3"

    def test_configure_classmethod_sets_class_vars(self):
        NexusConnector.configure(php_binary="php8.2", nexus_script="/tmp/test.php")
        assert NexusConnector.PHP_BINARY == "php8.2"
        assert NexusConnector.NEXUS_SCRIPT == "/tmp/test.php"

    def test_configure_reset(self):
        NexusConnector.configure()

    def test_script_from_env_var(self, monkeypatch):
        monkeypatch.setenv("NEXUS_CLI_SCRIPT", "/env/nexus.php")
        nc = NexusConnector()
        assert nc._script == "/env/nexus.php"

    def test_php_from_env_var(self, monkeypatch):
        monkeypatch.setenv("NEXUS_PHP_BINARY", "php8.3")
        nc = NexusConnector(php_binary=None)
        assert nc._php == "php8.3"

    def test_constructor_overrides_env(self, monkeypatch):
        monkeypatch.setenv("NEXUS_PHP_BINARY", "php8.2")
        nc = NexusConnector(php_binary="php8.4")
        assert nc._php == "php8.4"


class TestNexusConnectorGetScript:
    def test_raises_when_not_configured(self):
        NexusConnector.NEXUS_SCRIPT = None
        with pytest.raises(NexusConnectionError, match="not configured"):
            NexusConnector._get_script()

    def test_returns_script_when_configured(self):
        NexusConnector.NEXUS_SCRIPT = "/path/to/nexus.php"
        assert NexusConnector._get_script() == "/path/to/nexus.php"

    def test_cleanup(self):
        NexusConnector.NEXUS_SCRIPT = None
        NexusConnector.PHP_BINARY = "php"


class TestNexusConnectorExecution:
    @pytest.mark.skipif(
        not _has_php or not os.path.exists("bin/nexus-cli.php"),
        reason="PHP or bin/nexus-cli.php not available",
    )
    def test_execute_with_real_script(self):
        NexusConnector.configure(nexus_script="bin/nexus-cli.php")
        import asyncio

        result = asyncio.run(
            NexusConnector.call(
                "period.verify_open",
                {"period": "2026-05", "tenant_id": "test"},
            )
        )
        assert result.get("success") is True
        assert result.get("operation") == "period.verify_open"

    @pytest.mark.skipif(
        not _has_php or not os.path.exists("bin/nexus-cli.php"),
        reason="PHP or bin/nexus-cli.php not available",
    )
    def test_compensate_with_real_script(self):
        NexusConnector.configure(nexus_script="bin/nexus-cli.php")
        import asyncio

        result = asyncio.run(
            NexusConnector.call(
                "depreciation.calculate",
                {"run_id": "NX-test", "tenant_id": "test"},
            )
        )
        assert result.get("success") is True

    def test_cleanup_after(self):
        NexusConnector.NEXUS_SCRIPT = None
        NexusConnector.PHP_BINARY = "php"
