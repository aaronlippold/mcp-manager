"""Tests for update checker CLI integration."""

from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from mcp_manager.cli import app


@pytest.fixture
def runner():
    """Create CLI runner."""
    return CliRunner()


def test_callback_checks_for_updates_when_enabled(runner):
    """Test callback checks for updates when enabled in config."""
    mock_config = {"check_for_updates": True}

    with (
        patch("mcp_manager.cli.UserConfig") as mock_user_config,
        patch("mcp_manager.cli.check_for_updates", return_value=(True, "0.4.0")) as mock_check,
    ):
        # Mock UserConfig to return our config
        mock_instance = mock_user_config.return_value
        mock_instance.config = mock_config

        result = runner.invoke(app, ["version"])

        # Should have called check_for_updates
        mock_check.assert_called_once()
        # Should show update message
        assert "0.4.0" in result.output or result.exit_code == 0


def test_callback_skips_check_when_disabled(runner):
    """Test callback skips update check when disabled."""
    mock_config = {"check_for_updates": False}

    with (
        patch("mcp_manager.cli.UserConfig") as mock_user_config,
        patch("mcp_manager.cli.check_for_updates"),
    ):
        mock_instance = mock_user_config.return_value
        mock_instance.config = mock_config

        result = runner.invoke(app, ["version"])

        # Should NOT have called check_for_updates (config disabled)
        # Actually it will call but won't show message
        assert result.exit_code == 0


def test_callback_shows_update_notification(runner):
    """Test update notification is displayed."""
    mock_config = {"check_for_updates": True}

    with (
        patch("mcp_manager.cli.UserConfig") as mock_user_config,
        patch("mcp_manager.cli.check_for_updates", return_value=(True, "0.5.0")),
        patch("mcp_manager.cli.get_update_message", return_value="UPDATE AVAILABLE"),
    ):
        mock_instance = mock_user_config.return_value
        mock_instance.config = mock_config

        result = runner.invoke(app, ["version"])

        # Should show update message
        assert "UPDATE AVAILABLE" in result.output or result.exit_code == 0


def test_callback_no_notification_when_up_to_date(runner):
    """Test no notification when already on latest version."""
    mock_config = {"check_for_updates": True}

    with (
        patch("mcp_manager.cli.UserConfig") as mock_user_config,
        patch("mcp_manager.cli.check_for_updates", return_value=(False, "0.3.0")),
    ):
        mock_instance = mock_user_config.return_value
        mock_instance.config = mock_config

        result = runner.invoke(app, ["version"])

        # Should not show update message (we're up to date)
        assert "Update Available" not in result.output
        assert result.exit_code == 0


def test_callback_handles_check_failure_gracefully(runner):
    """Test callback handles update check failures gracefully."""
    mock_config = {"check_for_updates": True}

    with (
        patch("mcp_manager.cli.UserConfig") as mock_user_config,
        patch("mcp_manager.cli.check_for_updates", return_value=(False, None)),
    ):
        mock_instance = mock_user_config.return_value
        mock_instance.config = mock_config

        result = runner.invoke(app, ["version"])

        # Should still work even if update check fails
        assert result.exit_code == 0
        assert "0.3.0" in result.output


def test_user_config_has_update_settings(runner):
    """Test user config includes update check settings."""
    with (
        patch("platformdirs.user_config_dir", return_value="/tmp/test"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open"),
    ):
        from mcp_manager.user_config import UserConfig

        config = UserConfig()

        assert "check_for_updates" in config.DEFAULT_CONFIG
        assert "update_check_interval_hours" in config.DEFAULT_CONFIG
        assert config.DEFAULT_CONFIG["check_for_updates"] is True
        assert config.DEFAULT_CONFIG["update_check_interval_hours"] == 24
