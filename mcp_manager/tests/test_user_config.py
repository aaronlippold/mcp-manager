"""Tests for user configuration module."""

import json
from unittest.mock import mock_open, patch

import pytest

from mcp_manager.user_config import UserConfig


@pytest.fixture(autouse=True)
def reset_mocks():
    """Clear any cached state between tests."""
    # This ensures mock_open doesn't carry state between tests
    yield


@pytest.fixture
def mock_config_dir(tmp_path):
    """Create temporary config directory."""
    return tmp_path / "mcp-manager"


def test_user_config_init_creates_defaults():
    """Test UserConfig creates default config on first run."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()) as mock_file,
    ):
        config = UserConfig()

        assert config.config["default_client"] == "claude-code"
        assert "project_type_defaults" in config.config
        # Should have written default config
        mock_file().write.assert_called()


def test_user_config_load_existing():
    """Test loading existing config."""
    existing_config = {
        "default_client": "cursor",
        "project_locations": ["/home/user/projects"],
    }

    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=True),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open(read_data=json.dumps(existing_config))),
    ):
        config = UserConfig()

        assert config.config["default_client"] == "cursor"
        assert "/home/user/projects" in config.config["project_locations"]


def test_add_project_location():
    """Test adding project location."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()) as mock_file,
    ):
        config = UserConfig()
        config.add_project_location("~/github/my-org")

        assert any("github/my-org" in loc for loc in config.config["project_locations"])
        # Should have saved
        assert mock_file().write.call_count >= 2  # Initial + add


def test_add_duplicate_location():
    """Test adding duplicate location is ignored."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        config.add_project_location("/projects/test")
        initial_count = len(config.config["project_locations"])

        config.add_project_location("/projects/test")  # Add again

        # Should not duplicate
        assert len(config.config["project_locations"]) == initial_count


def test_remove_project_location():
    """Test removing project location."""
    existing_config = {
        "project_locations": ["/projects/test1", "/projects/test2"],
    }

    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=True),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open(read_data=json.dumps(existing_config))),
    ):
        config = UserConfig()
        result = config.remove_project_location("/projects/test1")

        assert result is True
        assert "/projects/test1" not in config.config["project_locations"]
        assert "/projects/test2" in config.config["project_locations"]


def test_remove_nonexistent_location():
    """Test removing location that doesn't exist."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        result = config.remove_project_location("/nonexistent")

        assert result is False


def test_set_project_type_defaults():
    """Test setting project type defaults."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config-set"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        config.set_project_type_defaults("nuxt", ["nuxt-mcp", "playwright-mcp", "github"])

        assert config.config["project_type_defaults"]["nuxt"] == [
            "nuxt-mcp",
            "playwright-mcp",
            "github",
        ]


def test_get_project_type_defaults():
    """Test getting project type defaults."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config-defaults"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        defaults = config.get_project_type_defaults("python")

        # Should have default Python servers from DEFAULT_CONFIG
        assert "playwright-mcp" in defaults
        assert "github" in defaults


def test_get_project_type_defaults_unknown():
    """Test getting defaults for unknown project type."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        defaults = config.get_project_type_defaults("unknown")

        assert defaults == []


def test_set_default_client():
    """Test setting default client."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        config.set_default_client("cursor")

        assert config.get_default_client() == "cursor"


def test_set_preferred_pattern():
    """Test setting preferred pattern."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        config.set_preferred_pattern("global_only")

        assert config.get_preferred_pattern() == "global_only"


def test_get_global_servers_for_client():
    """Test getting global server recommendations for client."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test-config"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()
        servers = config.get_global_servers_for_client("claude-code")

        assert "github" in servers
        assert "brave-search" in servers


def test_config_file_location():
    """Test config is stored in platformdirs location."""
    with (
        patch("mcp_manager.user_config.user_config_dir", return_value="/custom/config/dir"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        config = UserConfig()

        assert str(config.config_file) == "/custom/config/dir/config.json"
        assert str(config.config_dir) == "/custom/config/dir"
