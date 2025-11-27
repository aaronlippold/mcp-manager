"""Tests for configuration validator."""

import json
from pathlib import Path
from unittest.mock import mock_open, patch

import pytest

from mcp_manager.validator import ConfigValidator, ValidationResult


@pytest.fixture
def mock_path():
    """Mock config file path."""
    return Path("/tmp/test_config.json")


@pytest.fixture
def mock_config_docker():
    """Mock config with Docker servers."""
    return {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_actual_token"},
            },
            "brave-search": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "mcp/brave-search"],
                "env": {"BRAVE_API_KEY": "actual_key"},
            },
        }
    }


@pytest.fixture
def mock_config_npx():
    """Mock config with npx servers (deprecated)."""
    return {
        "mcpServers": {
            "puppeteer": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-puppeteer"]},
            "playwright": {"command": "npx", "args": ["-y", "@playwright/mcp@latest"]},
        }
    }


@pytest.fixture
def mock_config_mixed():
    """Mock config with Docker, uvx, and npx."""
    return {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_token"},
            },
            "playwright-mcp": {"command": "uvx", "args": ["playwright-mcp"]},
            "puppeteer": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-puppeteer"]},
        }
    }


@pytest.fixture
def mock_config_placeholders():
    """Mock config with placeholder tokens."""
    return {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "<YOUR_TOKEN>"},
            }
        }
    }


def test_validation_result_init():
    """Test ValidationResult initialization."""
    result = ValidationResult()
    assert len(result.warnings) == 0
    assert len(result.errors) == 0
    assert len(result.info) == 0
    assert result.servers_checked == 0
    assert result.is_healthy is True


def test_validation_result_add_warning():
    """Test adding warnings."""
    result = ValidationResult()
    result.add_warning("Test warning", server="test-server", recommendation="Do something")

    assert len(result.warnings) == 1
    assert result.warnings[0]["message"] == "Test warning"
    assert result.warnings[0]["server"] == "test-server"
    assert result.is_healthy is True  # Warnings don't affect health


def test_validation_result_add_error():
    """Test adding errors."""
    result = ValidationResult()
    result.add_error("Test error", server="test-server", fix="Fix it")

    assert len(result.errors) == 1
    assert result.errors[0]["message"] == "Test error"
    assert result.is_healthy is False  # Errors make it unhealthy


def test_validator_missing_file(mock_path):
    """Test validation when config file doesn't exist."""
    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=False),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert len(result.errors) == 1
        assert "not found" in result.errors[0]["message"]
        assert not result.is_healthy


def test_validator_invalid_json(mock_path):
    """Test validation with invalid JSON."""
    invalid_json = "{ invalid json }"

    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=invalid_json)),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert len(result.errors) >= 1
        assert any("Invalid JSON" in e["message"] for e in result.errors)


def test_validator_docker_servers_healthy(mock_config_docker, mock_path):
    """Test validation of Docker servers."""
    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_config_docker))),
        patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert result.servers_checked == 2
        assert len(result.errors) == 0
        assert result.is_healthy


def test_validator_detects_npx(mock_config_npx, mock_path):
    """Test detection of deprecated npx runtime."""
    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_config_npx))),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        # Should have warnings for both npx servers
        assert len(result.warnings) >= 2
        assert any("npx" in w["message"] for w in result.warnings)
        assert any("deprecated" in w["message"].lower() for w in result.warnings)


def test_validator_suggests_alternatives(mock_config_npx, mock_path):
    """Test that validator suggests alternatives for npx."""
    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_config_npx))),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        # Check recommendations provided
        for warning in result.warnings:
            if warning["server"] in ["puppeteer", "playwright"]:
                assert warning["recommendation"] is not None
                assert (
                    "playwright-mcp" in warning["recommendation"] or "uvx" in warning["recommendation"]
                )


def test_validator_mixed_runtimes(mock_config_mixed, mock_path):
    """Test validation with mixed Docker, uvx, and npx."""
    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_config_mixed))),
        patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])),
        patch("mcp_manager.dependency_checker.check_uv", return_value=(True, [])),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert result.servers_checked == 3
        # Should warn about puppeteer (npx) but not github (docker) or playwright-mcp (uvx)
        npx_warnings = [w for w in result.warnings if "npx" in w["message"]]
        assert len(npx_warnings) == 1
        assert npx_warnings[0]["server"] == "puppeteer"


def test_validator_detects_placeholder_tokens(mock_config_placeholders, mock_path):
    """Test detection of placeholder environment variables."""
    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_config_placeholders))),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        # Should warn about placeholder token
        placeholder_warnings = [w for w in result.warnings if "placeholder" in w["message"].lower()]
        assert len(placeholder_warnings) >= 1
        assert placeholder_warnings[0]["server"] == "github"


def test_validator_missing_docker(mock_path):
    """Test when Docker is required but not installed."""
    config = {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
            }
        }
    }

    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(config))),
        patch("mcp_manager.dependency_checker.check_docker", return_value=(False, ["Docker"])),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert len(result.errors) >= 1
        assert any("Docker" in e["message"] for e in result.errors)
        assert not result.is_healthy


def test_validator_missing_uvx(mock_path):
    """Test when uvx is required but not installed."""
    config = {"mcpServers": {"playwright-mcp": {"command": "uvx", "args": ["playwright-mcp"]}}}

    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(config))),
        patch("mcp_manager.dependency_checker.check_uv", return_value=(False, ["uv"])),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert len(result.errors) >= 1
        assert any("uv" in e["message"].lower() for e in result.errors)
        assert not result.is_healthy


def test_validator_empty_config(mock_path):
    """Test validation of empty mcpServers."""
    config = {"mcpServers": {}}

    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(config))),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        assert result.servers_checked == 0
        assert len(result.errors) == 0
        assert result.is_healthy


def test_validator_no_mcp_servers_section(mock_path):
    """Test config without mcpServers section at all."""
    config = {"someOtherKey": "value"}

    with (
        patch("mcp_manager.validator.get_config_path", return_value=mock_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(config))),
    ):
        validator = ConfigValidator("claude-desktop")
        result = validator.validate()

        # Should have warning about missing mcpServers
        assert len(result.warnings) >= 1
        assert any("mcpServers" in w["message"] for w in result.warnings)
