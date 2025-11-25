"""Tests for project configuration module."""

import json
from pathlib import Path
from unittest.mock import mock_open, patch

import pytest

from mcp_manager.project_config import (
    detect_project_type,
    get_project_config,
    get_template_for_project_type,
    has_project_config,
)


def test_detect_project_type_python_pyproject():
    """Test detection of Python project with pyproject.toml."""
    mock_path = Path("/test/project")

    def mock_exists(self):
        return "pyproject.toml" in str(self)

    with patch.object(Path, "exists", mock_exists):
        project_type = detect_project_type(mock_path)
        assert project_type == "python"


def test_detect_project_type_python_setup():
    """Test detection of Python project with setup.py."""
    mock_path = Path("/test/project")

    def mock_exists(self):
        return "setup.py" in str(self)

    with patch.object(Path, "exists", mock_exists):
        project_type = detect_project_type(mock_path)
        assert project_type == "python"


def test_detect_project_type_nuxt():
    """Test detection of Nuxt project."""
    mock_path = Path("/test/project")
    package_json = {"dependencies": {"nuxt": "^3.0.0"}}

    def mock_exists(self):
        return "package.json" in str(self)

    with patch.object(Path, "exists", mock_exists), \
         patch("builtins.open", mock_open(read_data=json.dumps(package_json))):

        project_type = detect_project_type(mock_path)
        assert project_type == "nuxt"


def test_detect_project_type_vue():
    """Test detection of Vue project."""
    mock_path = Path("/test/project")
    package_json = {"dependencies": {"vue": "^3.0.0"}}

    def mock_exists(self):
        return "package.json" in str(self)

    with patch.object(Path, "exists", mock_exists), \
         patch("builtins.open", mock_open(read_data=json.dumps(package_json))):

        project_type = detect_project_type(mock_path)
        assert project_type == "vue"


def test_detect_project_type_react():
    """Test detection of React project."""
    mock_path = Path("/test/project")
    package_json = {"dependencies": {"react": "^18.0.0"}}

    def mock_exists(self):
        return "package.json" in str(self)

    with patch.object(Path, "exists", mock_exists), \
         patch("builtins.open", mock_open(read_data=json.dumps(package_json))):

        project_type = detect_project_type(mock_path)
        assert project_type == "react"


def test_detect_project_type_node():
    """Test detection of generic Node project."""
    mock_path = Path("/test/project")
    package_json = {"dependencies": {"express": "^4.0.0"}}

    def mock_exists(self):
        return "package.json" in str(self)

    with patch.object(Path, "exists", mock_exists), \
         patch("builtins.open", mock_open(read_data=json.dumps(package_json))):

        project_type = detect_project_type(mock_path)
        assert project_type == "node"


def test_detect_project_type_ruby():
    """Test detection of Ruby project."""
    mock_path = Path("/test/project")

    def mock_exists(self):
        return "Gemfile" in str(self)

    with patch.object(Path, "exists", mock_exists):
        project_type = detect_project_type(mock_path)
        assert project_type == "ruby"


def test_detect_project_type_go():
    """Test detection of Go project."""
    mock_path = Path("/test/project")

    def mock_exists(self):
        return "go.mod" in str(self)

    with patch.object(Path, "exists", mock_exists):
        project_type = detect_project_type(mock_path)
        assert project_type == "go"


def test_detect_project_type_rust():
    """Test detection of Rust project."""
    mock_path = Path("/test/project")

    def mock_exists(self):
        return "Cargo.toml" in str(self)

    with patch.object(Path, "exists", mock_exists):
        project_type = detect_project_type(mock_path)
        assert project_type == "rust"


def test_detect_project_type_minimal():
    """Test detection of minimal/unknown project."""
    mock_path = Path("/test/project")

    with patch.object(Path, "exists", return_value=False):
        project_type = detect_project_type(mock_path)
        assert project_type == "minimal"


def test_get_project_config_exists():
    """Test loading existing .mcp.json."""
    mcp_config = {
        "mcpServers": {
            "playwright-mcp": {
                "command": "uvx",
                "args": ["playwright-mcp"]
            }
        }
    }

    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data=json.dumps(mcp_config))):

        config = get_project_config()
        assert "mcpServers" in config
        assert "playwright-mcp" in config["mcpServers"]


def test_get_project_config_not_exists():
    """Test when .mcp.json doesn't exist."""
    with patch("pathlib.Path.exists", return_value=False):
        config = get_project_config()
        assert config == {"mcpServers": {}}


def test_get_project_config_invalid_json():
    """Test handling of invalid JSON in .mcp.json."""
    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data="{ invalid json")):

        config = get_project_config()
        assert config == {"mcpServers": {}}


def test_has_project_config_exists():
    """Test checking for .mcp.json existence."""
    with patch("pathlib.Path.exists", return_value=True):
        assert has_project_config() is True


def test_has_project_config_not_exists():
    """Test when .mcp.json doesn't exist."""
    with patch("pathlib.Path.exists", return_value=False):
        assert has_project_config() is False


def test_get_template_for_project_type_python():
    """Test Python project template."""
    template = get_template_for_project_type("python")
    assert "mcpServers" in template
    assert "playwright-mcp" in template["mcpServers"]


def test_get_template_for_project_type_minimal():
    """Test minimal project template."""
    template = get_template_for_project_type("minimal")
    assert "mcpServers" in template
    assert len(template["mcpServers"]) == 0


def test_get_template_for_project_type_all():
    """Test all project type templates."""
    project_types = ["python", "nuxt", "vue", "react", "node", "ruby", "go", "rust", "minimal"]

    for ptype in project_types:
        template = get_template_for_project_type(ptype)
        assert "mcpServers" in template
        assert isinstance(template["mcpServers"], dict)
