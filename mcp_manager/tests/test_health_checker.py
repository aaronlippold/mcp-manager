"""Tests for health checker module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest

from mcp_manager.health_checker import HealthChecker


@pytest.fixture
def mock_config_path():
    """Mock config file path."""
    return Path("/tmp/test_config.json")


@pytest.fixture
def mock_docker_config():
    """Mock config with Docker server."""
    return {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_test"},
            }
        }
    }


@pytest.fixture
def mock_uvx_config():
    """Mock config with uvx server."""
    return {"mcpServers": {"playwright-mcp": {"command": "uvx", "args": ["playwright-mcp"]}}}


def test_health_checker_init(mock_config_path):
    """Test HealthChecker initialization."""
    with patch("mcp_manager.health_checker.get_config_path", return_value=mock_config_path):
        checker = HealthChecker("claude-code")
        assert checker.client == "claude-code"
        assert checker.config_path == mock_config_path


def test_check_runtime_docker_available():
    """Test Docker runtime check when available."""
    checker = HealthChecker()

    with patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])):
        ok, msg = checker._check_runtime("docker")
        assert ok is True
        assert "Docker running" in msg


def test_check_runtime_docker_missing():
    """Test Docker runtime check when missing."""
    checker = HealthChecker()

    with patch("mcp_manager.dependency_checker.check_docker", return_value=(False, ["Docker"])):
        ok, msg = checker._check_runtime("docker")
        assert ok is False
        assert "Docker" in msg


def test_check_runtime_uvx_available():
    """Test uvx runtime check when available."""
    checker = HealthChecker()

    with patch("mcp_manager.dependency_checker.check_uv", return_value=(True, [])):
        ok, msg = checker._check_runtime("uvx")
        assert ok is True
        assert "uvx available" in msg


def test_check_runtime_unknown():
    """Test unknown runtime."""
    checker = HealthChecker()
    ok, msg = checker._check_runtime("unknown")
    assert ok is False
    assert "Unknown command" in msg


def test_test_all_servers_no_config(mock_config_path):
    """Test when config file doesn't exist."""
    with (
        patch("mcp_manager.health_checker.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=False),
    ):
        checker = HealthChecker()
        results = checker.test_all_servers()
        assert results == []


def test_test_all_servers_with_servers(mock_config_path, mock_docker_config):
    """Test checking all servers."""
    with (
        patch("mcp_manager.health_checker.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_docker_config))),
        patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])),
        patch.object(HealthChecker, "_test_initialize", return_value=250),
    ):
        checker = HealthChecker()
        results = checker.test_all_servers()

        assert len(results) == 1
        assert results[0]["name"] == "github"
        assert results[0]["status"] == "healthy"
        assert results[0]["startup_time"] == 250


def test_test_server_docker_healthy(mock_docker_config):
    """Test healthy Docker server."""
    checker = HealthChecker()
    server_config = mock_docker_config["mcpServers"]["github"]

    with (
        patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])),
        patch.object(checker, "_test_initialize", return_value=200),
    ):
        result = checker.test_server("github", server_config)

        assert result["name"] == "github"
        assert result["status"] == "healthy"
        assert result["startup_time"] == 200
        assert any("Runtime available" in str(check) for check in result["checks"])


def test_test_server_runtime_missing():
    """Test server with missing runtime."""
    checker = HealthChecker()
    config = {"command": "docker", "args": ["run", "-i", "--rm", "test"], "env": {}}

    with patch("mcp_manager.dependency_checker.check_docker", return_value=(False, ["Docker"])):
        result = checker.test_server("test", config)

        assert result["status"] == "error"
        assert "Docker" in result["error"]


def test_test_server_with_placeholder_env():
    """Test server with placeholder environment variables."""
    checker = HealthChecker()
    config = {
        "command": "docker",
        "args": ["run", "-i", "--rm", "test"],
        "env": {"API_KEY": "<YOUR_TOKEN>"},
    }

    with patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])):
        result = checker.test_server("test", config)

        # Should have a check for placeholder env var
        env_checks = [c for c in result["checks"] if "Env:" in c[0]]
        assert len(env_checks) > 0
        assert not env_checks[0][1]  # Should be False (placeholder detected)


def test_test_initialize_success():
    """Test successful server initialization."""
    checker = HealthChecker()

    mock_response = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "test", "version": "1.0"},
            },
        }
    )

    mock_process = MagicMock()
    mock_process.returncode = 0
    mock_process.stdout = mock_response.encode()

    with patch("subprocess.run", return_value=mock_process):
        elapsed = checker._test_initialize("docker", ["run", "-i", "--rm", "test"], {})
        assert elapsed >= 0  # Can be 0 for very fast responses
        assert isinstance(elapsed, int)


def test_test_initialize_timeout():
    """Test server timeout."""
    checker = HealthChecker()

    import subprocess

    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 10)):
        with pytest.raises(Exception, match="timeout"):
            checker._test_initialize("docker", ["run"], {})


def test_test_initialize_exit_code_error():
    """Test server returns non-zero exit code."""
    checker = HealthChecker()

    mock_process = MagicMock()
    mock_process.returncode = 1
    mock_process.stderr = b"Error message"

    with patch("subprocess.run", return_value=mock_process):
        with pytest.raises(Exception, match="Exit code"):
            checker._test_initialize("docker", ["run"], {})


def test_test_initialize_invalid_json():
    """Test server returns invalid JSON."""
    checker = HealthChecker()

    mock_process = MagicMock()
    mock_process.returncode = 0
    mock_process.stdout = b"not json"

    with patch("subprocess.run", return_value=mock_process):
        with pytest.raises(Exception, match="Invalid JSON"):
            checker._test_initialize("docker", ["run"], {})
