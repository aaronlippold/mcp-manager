"""Tests for registry manager module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest

from mcp_manager.registry_manager import RegistryManager


@pytest.fixture
def mock_registry_file():
    """Mock registry config file."""
    return Path.home() / ".mcp_manager_registries.json"


def test_registry_manager_init():
    """Test RegistryManager initialization."""
    with patch("pathlib.Path.exists", return_value=False):
        manager = RegistryManager()
        assert "builtin" in manager.registries
        assert "official" in manager.registries


def test_load_registries_with_custom(mock_registry_file):
    """Test loading registries with custom entries."""
    custom_config = {
        "myregistry": {
            "type": "api",
            "url": "https://example.com/registry",
            "enabled": True
        }
    }

    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(custom_config))):

        manager = RegistryManager()
        assert "myregistry" in manager.registries
        assert manager.registries["myregistry"]["url"] == "https://example.com/registry"


def test_add_registry():
    """Test adding a custom registry."""
    with patch("pathlib.Path.exists", return_value=False), \
         patch("builtins.open", mock_open()) as mock_file:

        manager = RegistryManager()
        manager.add_registry("test", "https://test.com/api", auth_key="secret123", description="Test registry")

        assert "test" in manager.registries
        assert manager.registries["test"]["url"] == "https://test.com/api"
        assert manager.registries["test"]["auth_key"] == "secret123"
        # Verify save was called
        mock_file().write.assert_called()


def test_remove_registry_success():
    """Test removing a custom registry."""
    custom_config = {
        "custom": {
            "type": "api",
            "url": "https://custom.com"
        }
    }

    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(custom_config))) as mock_file:

        manager = RegistryManager()
        result = manager.remove_registry("custom")

        assert result is True
        assert "custom" not in manager.registries


def test_remove_registry_default_rejected():
    """Test that default registries cannot be removed."""
    with patch("pathlib.Path.exists", return_value=False):
        manager = RegistryManager()

        assert manager.remove_registry("builtin") is False
        assert manager.remove_registry("official") is False
        assert "builtin" in manager.registries
        assert "official" in manager.registries


def test_remove_registry_not_found():
    """Test removing non-existent registry."""
    with patch("pathlib.Path.exists", return_value=False):
        manager = RegistryManager()
        result = manager.remove_registry("nonexistent")
        assert result is False


def test_get_enabled_registries():
    """Test getting only enabled registries."""
    with patch("pathlib.Path.exists", return_value=False):
        manager = RegistryManager()
        enabled = manager.get_enabled_registries()

        assert "builtin" in enabled
        assert "official" in enabled
        assert all(reg.get("enabled", True) for reg in enabled.values())


def test_fetch_from_builtin_registry():
    """Test fetching from builtin registry."""
    with patch("pathlib.Path.exists", return_value=False):
        manager = RegistryManager()
        results = manager.fetch_from_registry("builtin", "github")

        assert len(results) > 0
        # Should return tuples of (name, MCPServer)
        assert isinstance(results[0], tuple)


def test_fetch_from_api_registry_success():
    """Test fetching from API registry."""
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "servers": [
            {"server": {"name": "test/server"}},
            {"server": {"name": "another/server"}}
        ]
    }
    mock_response.raise_for_status = MagicMock()

    with patch("pathlib.Path.exists", return_value=False), \
         patch("mcp_manager.registry_manager.REQUESTS_AVAILABLE", True), \
         patch("mcp_manager.registry_manager.requests.get", return_value=mock_response):

        manager = RegistryManager()
        results = manager.fetch_from_registry("official", "test", limit=10)

        assert len(results) == 2


def test_fetch_from_api_with_auth():
    """Test API fetch with authentication."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"servers": []}

    custom_config = {
        "private": {
            "type": "api",
            "url": "https://private.com/api",
            "auth_key": "secret123"
        }
    }

    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(custom_config))), \
         patch("mcp_manager.registry_manager.REQUESTS_AVAILABLE", True), \
         patch("mcp_manager.registry_manager.requests.get", return_value=mock_response) as mock_get:

        manager = RegistryManager()
        manager.fetch_from_registry("private", "test")

        # Verify auth header was sent
        call_kwargs = mock_get.call_args.kwargs
        assert "headers" in call_kwargs
        assert call_kwargs["headers"]["Authorization"] == "Bearer secret123"


def test_fetch_from_api_with_corporate_ssl():
    """Test API fetch with corporate SSL certificates."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"servers": []}

    with patch("pathlib.Path.exists", return_value=False), \
         patch("mcp_manager.registry_manager.REQUESTS_AVAILABLE", True), \
         patch("mcp_manager.registry_manager.get_ca_bundle", return_value="/corp.pem"), \
         patch("mcp_manager.registry_manager.requests.get", return_value=mock_response) as mock_get:

        manager = RegistryManager()
        manager.fetch_from_registry("official", "")

        # Verify corporate SSL was used
        call_kwargs = mock_get.call_args.kwargs
        assert call_kwargs["verify"] == "/corp.pem"


def test_fetch_from_nonexistent_registry():
    """Test fetching from registry that doesn't exist."""
    with patch("pathlib.Path.exists", return_value=False):
        manager = RegistryManager()
        results = manager.fetch_from_registry("nonexistent")
        assert results == []
