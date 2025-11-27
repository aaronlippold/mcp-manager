"""Tests for update checker module."""

import time
from unittest.mock import MagicMock, mock_open, patch

from mcp_manager.update_checker import (
    check_for_updates,
    compare_versions,
    get_latest_version,
    get_update_message,
    record_update_check,
    should_check_for_updates,
)


def test_compare_versions_newer():
    """Test version comparison when latest is newer."""
    assert compare_versions("0.2.6", "0.3.0") is True


def test_compare_versions_same():
    """Test version comparison when versions are same."""
    assert compare_versions("0.3.0", "0.3.0") is False


def test_compare_versions_older():
    """Test version comparison when latest is older."""
    assert compare_versions("0.3.0", "0.2.6") is False


def test_get_latest_version_success():
    """Test successfully getting latest version from PyPI."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"info": {"version": "0.4.0"}}
    mock_response.raise_for_status = MagicMock()

    with (
        patch("mcp_manager.update_checker.REQUESTS_AVAILABLE", True),
        patch("mcp_manager.update_checker.requests.get", return_value=mock_response),
    ):
        version = get_latest_version()
        assert version == "0.4.0"


def test_get_latest_version_no_requests():
    """Test when requests library not available."""
    with patch("mcp_manager.update_checker.REQUESTS_AVAILABLE", False):
        version = get_latest_version()
        assert version is None


def test_get_latest_version_error():
    """Test handling PyPI API errors."""
    with (
        patch("mcp_manager.update_checker.REQUESTS_AVAILABLE", True),
        patch("mcp_manager.update_checker.requests.get", side_effect=Exception("API Error")),
    ):
        version = get_latest_version()
        assert version is None


def test_should_check_for_updates_no_timestamp():
    """Test when no previous check timestamp exists."""
    with patch("pathlib.Path.exists", return_value=False), patch("pathlib.Path.mkdir"):
        assert should_check_for_updates() is True


def test_should_check_for_updates_old_timestamp():
    """Test when last check was >24 hours ago."""
    old_timestamp = time.time() - (25 * 3600)  # 25 hours ago

    with (
        patch("pathlib.Path.exists", return_value=True),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open(read_data=str(old_timestamp))),
    ):
        assert should_check_for_updates(check_interval_hours=24) is True


def test_should_check_for_updates_recent():
    """Test when last check was recent."""
    recent_timestamp = time.time() - (1 * 3600)  # 1 hour ago

    with (
        patch("pathlib.Path.exists", return_value=True),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open(read_data=str(recent_timestamp))),
    ):
        assert should_check_for_updates(check_interval_hours=24) is False


def test_record_update_check():
    """Test recording update check timestamp."""
    with patch("pathlib.Path.mkdir"), patch("builtins.open", mock_open()) as mock_file:
        record_update_check()

        # Should have written timestamp
        mock_file().write.assert_called_once()
        written_data = mock_file().write.call_args[0][0]
        # Should be a timestamp (float as string)
        assert float(written_data) > 0


def test_check_for_updates_available():
    """Test when update is available."""
    with (
        patch("mcp_manager.update_checker.should_check_for_updates", return_value=True),
        patch("mcp_manager.update_checker.get_latest_version", return_value="0.4.0"),
        patch("mcp_manager.update_checker.record_update_check"),
        patch("mcp_manager.update_checker.__version__", "0.3.0"),
    ):
        available, latest = check_for_updates()

        assert available is True
        assert latest == "0.4.0"


def test_check_for_updates_not_available():
    """Test when no update available."""
    with (
        patch("mcp_manager.update_checker.should_check_for_updates", return_value=True),
        patch("mcp_manager.update_checker.get_latest_version", return_value="0.3.0"),
        patch("mcp_manager.update_checker.record_update_check"),
        patch("mcp_manager.update_checker.__version__", "0.3.0"),
    ):
        available, latest = check_for_updates()

        assert available is False
        assert latest == "0.3.0"


def test_check_for_updates_skip_recent():
    """Test skipping check when recently checked."""
    with patch("mcp_manager.update_checker.should_check_for_updates", return_value=False):
        available, latest = check_for_updates(force=False)

        assert available is False
        assert latest is None


def test_check_for_updates_force():
    """Test forcing update check."""
    with (
        patch("mcp_manager.update_checker.get_latest_version", return_value="0.4.0"),
        patch("mcp_manager.update_checker.record_update_check"),
        patch("mcp_manager.update_checker.__version__", "0.3.0"),
    ):
        available, latest = check_for_updates(force=True)

        assert available is True
        assert latest == "0.4.0"


def test_get_update_message():
    """Test update message formatting."""
    message = get_update_message("0.4.0")

    assert "0.4.0" in message
    assert "pip install --upgrade" in message
    assert "mcp-manager" in message
