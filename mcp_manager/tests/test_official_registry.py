"""Tests for official registry integration."""

import json
import os
from unittest.mock import MagicMock, patch

import pytest

from mcp_manager.official_registry import (
    fetch_official_registry,
    get_ca_bundle,
    parse_registry_server,
    search_official_registry,
)


def test_get_ca_bundle_with_ssl_cert_file():
    """Test CA bundle detection with SSL_CERT_FILE."""
    test_cert = "/tmp/test-cert.pem"

    with patch("os.path.exists", return_value=True), \
         patch.dict(os.environ, {"SSL_CERT_FILE": test_cert}):

        bundle = get_ca_bundle()
        assert bundle == test_cert


def test_get_ca_bundle_priority_order():
    """Test CA bundle checks in correct priority order."""
    with patch("os.path.exists", return_value=True), \
         patch.dict(os.environ, {
             "REQUESTS_CA_BUNDLE": "/req.pem",
             "CURL_CA_BUNDLE": "/curl.pem",
             "SSL_CERT_FILE": "/ssl.pem"
         }):

        bundle = get_ca_bundle()
        # Should return REQUESTS_CA_BUNDLE first (highest priority)
        assert bundle == "/req.pem"


def test_get_ca_bundle_no_certs():
    """Test when no CA bundle environment variables are set."""
    with patch.dict(os.environ, {}, clear=True):
        bundle = get_ca_bundle()
        assert bundle is None


def test_fetch_official_registry_success():
    """Test successful fetch from official registry."""
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "servers": [
            {"server": {"name": "test/server", "description": "Test"}},
            {"server": {"name": "another/server", "description": "Another"}}
        ]
    }
    mock_response.raise_for_status = MagicMock()

    with patch("mcp_manager.official_registry.REQUESTS_AVAILABLE", True), \
         patch("mcp_manager.official_registry.requests.get", return_value=mock_response):

        servers = fetch_official_registry(limit=10)
        assert len(servers) == 2


def test_fetch_official_registry_no_requests():
    """Test when requests library not available."""
    with patch("mcp_manager.official_registry.REQUESTS_AVAILABLE", False):
        servers = fetch_official_registry()
        assert servers == []


def test_fetch_official_registry_with_corporate_ssl():
    """Test fetch respects corporate SSL certificates."""
    mock_response = MagicMock()
    mock_response.json.return_value = {"servers": []}

    with patch("mcp_manager.official_registry.REQUESTS_AVAILABLE", True), \
         patch("mcp_manager.official_registry.get_ca_bundle", return_value="/corp.pem"), \
         patch("mcp_manager.official_registry.requests.get", return_value=mock_response) as mock_get:

        fetch_official_registry.cache_clear()  # Clear cache
        servers = fetch_official_registry(limit=5)

        # Verify SSL cert was used
        mock_get.assert_called_once()
        call_kwargs = mock_get.call_args.kwargs
        assert call_kwargs["verify"] == "/corp.pem"


def test_parse_registry_server_docker():
    """Test parsing Docker (OCI) server from registry."""
    server_data = {
        "server": {
            "name": "test/docker-server",
            "description": "Test Docker server",
            "repository": {"url": "https://github.com/test/repo"},
            "packages": [{
                "registryType": "oci",
                "identifier": "docker.io/test/image:1.0.0"
            }]
        }
    }

    result = parse_registry_server(server_data)
    assert result is not None

    name, server = result
    assert name == "docker-server"
    assert server.mcp_config.command == "docker"
    assert "test/image" in server.mcp_config.args[3]  # Image name
    assert server.dependencies == ["Docker"]


def test_parse_registry_server_npm():
    """Test parsing npm server from registry."""
    server_data = {
        "server": {
            "name": "test/npm-server",
            "description": "Test npm server",
            "packages": [{
                "registryType": "npm",
                "identifier": "@test/package"
            }]
        }
    }

    result = parse_registry_server(server_data)
    assert result is not None

    name, server = result
    assert name == "npm-server"
    assert server.mcp_config.command == "npx"
    assert "@test/package" in server.mcp_config.args


def test_parse_registry_server_pypi():
    """Test parsing PyPI server from registry."""
    server_data = {
        "server": {
            "name": "test/python-server",
            "description": "Test Python server",
            "packages": [{
                "registryType": "pypi",
                "identifier": "test-package"
            }]
        }
    }

    result = parse_registry_server(server_data)
    assert result is not None

    name, server = result
    assert name == "python-server"
    assert server.mcp_config.command == "uvx"
    assert "test-package" in server.mcp_config.args
    assert server.dependencies == ["Python", "uv"]


def test_parse_registry_server_with_env_vars():
    """Test parsing server with environment variables."""
    server_data = {
        "server": {
            "name": "test/server",
            "description": "Test",
            "packages": [{
                "registryType": "oci",
                "identifier": "test/image",
                "environmentVariables": [
                    {"name": "API_KEY", "isSecret": True},
                    {"name": "CONFIG_URL"}
                ]
            }]
        }
    }

    result = parse_registry_server(server_data)
    assert result is not None

    name, server = result
    assert server.mcp_config.env is not None
    assert "API_KEY" in server.mcp_config.env
    assert "CONFIG_URL" in server.mcp_config.env


def test_parse_registry_server_remote():
    """Test parsing remote server (HTTP endpoint)."""
    server_data = {
        "server": {
            "name": "test/remote",
            "description": "Remote server",
            "remotes": [{"type": "http", "url": "https://example.com"}]
        }
    }

    result = parse_registry_server(server_data)
    # Remote servers not supported yet
    assert result is None


def test_search_official_registry():
    """Test searching official registry."""
    mock_servers = [
        {
            "server": {
                "name": "github/mcp",
                "description": "GitHub MCP server",
                "packages": [{
                    "registryType": "oci",
                    "identifier": "test/github"
                }]
            }
        }
    ]

    with patch("mcp_manager.official_registry.fetch_official_registry", return_value=mock_servers):
        matches = search_official_registry("github", limit=10)
        assert len(matches) > 0
        assert matches[0][0] == "mcp"


def test_search_official_registry_no_matches():
    """Test search with no matching servers."""
    with patch("mcp_manager.official_registry.fetch_official_registry", return_value=[]):
        matches = search_official_registry("nonexistent")
        assert matches == []
