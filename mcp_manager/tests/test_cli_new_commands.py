"""Tests for new CLI commands added in v0.3.0."""

import json
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest
from typer.testing import CliRunner

from mcp_manager.cli import app


@pytest.fixture
def runner():
    """Create CLI runner."""
    return CliRunner()


@pytest.fixture
def mock_config():
    """Mock MCP configuration."""
    return {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
                "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_test"}
            },
            "puppeteer": {
                "command": "npx",
                "args": ["-y", "@modelcontextprotocol/server-puppeteer"]
            }
        }
    }


def test_version_command(runner):
    """Test version command."""
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "0.3.0" in result.output


def test_validate_command_healthy_config(runner, mock_config):
    """Test validate command with healthy config."""
    mock_path = Path("/tmp/test.json")

    with patch("mcp_manager.cli.get_config_path", return_value=mock_path), \
         patch("mcp_manager.validator.get_config_path", return_value=mock_path), \
         patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(mock_config))), \
         patch("mcp_manager.dependency_checker.check_docker", return_value=(True, [])):

        result = runner.invoke(app, ["validate", "--client", "claude-code"])

        assert result.exit_code in [0, 1]  # 0 if healthy, 1 if warnings
        assert "Validating" in result.output


def test_init_command_python_project(runner):
    """Test init command for Python project."""
    with patch("pathlib.Path.exists", return_value=False), \
         patch("mcp_manager.cli.detect_project_type", return_value="python"), \
         patch("builtins.open", mock_open()) as mock_file:

        result = runner.invoke(app, ["init", "--template", "python"])

        assert result.exit_code == 0
        assert "Created .mcp.json" in result.output
        # Verify file was written
        mock_file().write.assert_called()


def test_init_command_file_exists(runner):
    """Test init command when .mcp.json already exists."""
    with patch("pathlib.Path.exists", return_value=True):
        result = runner.invoke(app, ["init"])

        assert result.exit_code == 1
        assert "already exists" in result.output


def test_init_command_with_force(runner):
    """Test init command with --force flag."""
    with patch("pathlib.Path.exists", return_value=True), \
         patch("mcp_manager.cli.detect_project_type", return_value="python"), \
         patch("builtins.open", mock_open()):

        result = runner.invoke(app, ["init", "--force"])

        assert result.exit_code == 0
        assert "Created .mcp.json" in result.output


def test_registry_list_command(runner):
    """Test registry list command."""
    result = runner.invoke(app, ["registry", "list"])

    assert result.exit_code == 0
    assert "builtin" in result.output
    assert "official" in result.output


def test_registry_add_command(runner):
    """Test registry add command."""
    with patch("builtins.open", mock_open()), \
         patch("pathlib.Path.exists", return_value=False):

        result = runner.invoke(app, [
            "registry", "add", "custom", "https://example.com/registry",
            "--auth-key", "secret123"
        ])

        assert result.exit_code == 0
        assert "Added registry" in result.output
        assert "custom" in result.output


def test_registry_remove_command(runner):
    """Test registry remove command."""
    custom_config = {"custom": {"type": "api", "url": "https://example.com"}}

    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(custom_config))):

        result = runner.invoke(app, ["registry", "remove", "custom"])

        assert result.exit_code == 0
        assert "Removed registry" in result.output


def test_registry_remove_default_rejected(runner):
    """Test that default registries can't be removed."""
    with patch("pathlib.Path.exists", return_value=False):
        result = runner.invoke(app, ["registry", "remove", "builtin"])

        assert result.exit_code == 1
        assert "Cannot remove default" in result.output


def test_search_with_source_builtin(runner):
    """Test search with --source builtin."""
    result = runner.invoke(app, ["search", "github", "--source", "builtin"])

    assert result.exit_code == 0
    assert "github" in result.output.lower()


def test_search_with_source_all(runner):
    """Test search with --source all."""
    mock_official = [("test-server", MagicMock(description="Test", maintainer="Test"))]

    with patch("mcp_manager.official_registry.search_official_registry", return_value=mock_official):
        result = runner.invoke(app, ["search", "test", "--source", "all"])

        assert result.exit_code == 0
        # Should show source column
        assert "Source" in result.output or "source" in result.output


def test_list_with_show_source(runner, mock_config):
    """Test list command with --show-source flag."""
    mock_path = Path("/tmp/test.json")

    with patch("mcp_manager.cli.get_config_path", return_value=mock_path), \
         patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(mock_config))), \
         patch("mcp_manager.project_config.get_project_config", return_value={"mcpServers": {}}):

        result = runner.invoke(app, ["list", "--show-source"])

        assert result.exit_code == 0
        # Should show source column
        assert "Source" in result.output or "global" in result.output


def test_batch_install(runner):
    """Test installing multiple servers at once."""
    result = runner.invoke(app, ["install", "nonexistent1", "nonexistent2"])

    assert result.exit_code == 0
    assert "Installing nonexistent1" in result.output
    assert "Installing nonexistent2" in result.output
    assert "Server not found" in result.output
