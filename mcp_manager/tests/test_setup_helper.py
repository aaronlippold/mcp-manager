"""Tests for setup helper module."""

import json
from pathlib import Path
from unittest.mock import mock_open, patch

import pytest

from mcp_manager.setup_helper import ORGANIZATION_PATTERNS, SetupHelper


@pytest.fixture
def mock_config_path():
    """Mock config file path."""
    return Path("/tmp/test_config.json")


@pytest.fixture
def mock_recommended_config():
    """Mock config following recommended pattern."""
    return {
        "mcpServers": {
            "github": {
                "command": "docker",
                "args": ["run", "-i", "--rm", "ghcr.io/github/github-mcp-server"],
            },
            "brave-search": {"command": "docker", "args": ["run", "-i", "--rm", "mcp/brave-search"]},
        }
    }


@pytest.fixture
def mock_messy_config():
    """Mock config with many npx servers."""
    return {
        "mcpServers": {
            "puppeteer": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-puppeteer"]},
            "playwright": {"command": "npx", "args": ["-y", "@playwright/mcp"]},
            "sqlite": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-sqlite"]},
            "postgres": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-postgres"]},
            "slack": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-slack"]},
        }
    }


def test_organization_patterns_defined():
    """Test that organization patterns are properly defined."""
    assert "recommended" in ORGANIZATION_PATTERNS
    assert "global_only" in ORGANIZATION_PATTERNS
    assert "project_only" in ORGANIZATION_PATTERNS

    for pattern in ORGANIZATION_PATTERNS.values():
        assert "name" in pattern
        assert "description" in pattern
        assert "pros" in pattern
        assert "cons" in pattern


def test_setup_helper_init(mock_config_path):
    """Test SetupHelper initialization."""
    with patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path):
        helper = SetupHelper("claude-code")
        assert helper.client == "claude-code"
        assert helper.config_path == mock_config_path


def test_analyze_no_config(mock_config_path):
    """Test analysis when config doesn't exist."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=False),
    ):
        helper = SetupHelper()
        analysis = helper.analyze_current_config()

        assert analysis["config_exists"] is False
        assert analysis["total_servers"] == 0


def test_analyze_recommended_pattern(mock_config_path, mock_recommended_config):
    """Test analysis of recommended pattern."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_recommended_config))),
        patch("mcp_manager.project_config.has_project_config", return_value=True),
    ):
        helper = SetupHelper()
        analysis = helper.analyze_current_config()

        assert analysis["total_servers"] == 2
        assert len(analysis["servers_by_runtime"]["docker"]) == 2
        assert len(analysis["servers_by_runtime"]["npx"]) == 0
        assert analysis["has_project_config"] is True
        assert analysis["detected_pattern"] == "recommended"


def test_analyze_messy_config(mock_config_path, mock_messy_config):
    """Test analysis of messy config with many npx servers."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_messy_config))),
        patch("mcp_manager.project_config.has_project_config", return_value=False),
    ):
        helper = SetupHelper()
        analysis = helper.analyze_current_config()

        assert analysis["total_servers"] == 5
        assert len(analysis["servers_by_runtime"]["npx"]) == 5
        assert analysis["has_project_config"] is False
        assert analysis["detected_pattern"] == "global_only"


def test_detect_pattern_recommended():
    """Test pattern detection for recommended setup."""
    helper = SetupHelper()
    analysis = {
        "total_servers": 2,
        "has_project_config": True,
    }

    pattern = helper._detect_pattern(analysis)
    assert pattern == "recommended"


def test_detect_pattern_global_only():
    """Test pattern detection for global-only."""
    helper = SetupHelper()
    analysis = {
        "total_servers": 10,
        "has_project_config": False,
    }

    pattern = helper._detect_pattern(analysis)
    assert pattern == "global_only"


def test_detect_pattern_project_only():
    """Test pattern detection for project-only."""
    helper = SetupHelper()
    analysis = {
        "total_servers": 0,
        "has_project_config": True,
    }

    pattern = helper._detect_pattern(analysis)
    assert pattern == "project_only"


def test_calculate_pattern_match_perfect(mock_config_path, mock_recommended_config):
    """Test pattern match calculation for perfect alignment."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_recommended_config))),
        patch("mcp_manager.project_config.has_project_config", return_value=True),
    ):
        helper = SetupHelper()
        match = helper.calculate_pattern_match("recommended")

        assert match["match_score"] == 100  # Perfect match
        assert len(match["differences"]) == 0


def test_calculate_pattern_match_with_issues(mock_config_path, mock_messy_config):
    """Test pattern match calculation with issues."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_messy_config))),
        patch("mcp_manager.project_config.has_project_config", return_value=False),
    ):
        helper = SetupHelper()
        match = helper.calculate_pattern_match("recommended")

        assert match["match_score"] < 100
        assert len(match["differences"]) > 0
        assert any("npx" in diff for diff in match["differences"])


def test_get_migration_preview_recommended(mock_config_path, mock_messy_config):
    """Test migration preview for recommended pattern."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(mock_messy_config))),
        patch("mcp_manager.project_config.has_project_config", return_value=False),
    ):
        helper = SetupHelper()
        preview = helper.get_migration_preview("recommended")

        assert preview["pattern"] == "recommended"
        assert len(preview["changes"]) > 0
        assert len(preview["steps"]) > 0

        # Should suggest moving servers and migrating npx
        assert any("npx" in change for change in preview["changes"])


def test_save_and_load_preference(mock_config_path):
    """Test saving and loading user preference."""
    with (
        patch("mcp_manager.setup_helper.get_config_path", return_value=mock_config_path),
        patch("builtins.open", mock_open()) as mock_file,
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
    ):
        helper = SetupHelper()
        helper.save_preference("recommended")

        assert helper.user_preference == "recommended"
        # Verify file was written
        mock_file().write.assert_called()


def test_get_saved_preference_exists():
    """Test loading existing preference."""
    preference_data = {"pattern": "global_only", "client": "claude-code"}

    with (
        patch("pathlib.Path.exists", return_value=True),
        patch("builtins.open", mock_open(read_data=json.dumps(preference_data))),
    ):
        helper = SetupHelper()
        pref = helper.get_saved_preference()

        assert pref == "global_only"


def test_get_saved_preference_not_exists():
    """Test when no preference saved."""
    with patch("pathlib.Path.exists", return_value=False):
        helper = SetupHelper()
        pref = helper.get_saved_preference()

        assert pref is None
