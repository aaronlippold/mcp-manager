"""Tests for project scanner module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest

from mcp_manager.project_scanner import ProjectInfo, ProjectScanner


@pytest.fixture(autouse=True)
def mock_platformdirs():
    """Mock platformdirs for all tests to prevent real file creation."""
    with (
        patch("mcp_manager.user_config.user_config_dir", return_value="/tmp/test-mcp-manager"),
        patch("mcp_manager.setup_helper.user_config_dir", return_value="/tmp/test-mcp-manager"),
        patch("mcp_manager.registry_manager.user_config_dir", return_value="/tmp/test-mcp-manager"),
    ):
        yield


@pytest.fixture
def mock_project_dir(tmp_path):
    """Create a mock project directory."""
    project = tmp_path / "test-project"
    project.mkdir()
    (project / "package.json").write_text('{"name": "test"}')
    return project


@pytest.fixture
def mock_project_with_mcp(tmp_path):
    """Create a mock project with .mcp.json."""
    project = tmp_path / "test-project-with-mcp"
    project.mkdir()
    (project / "pyproject.toml").write_text("")
    mcp_config = {"mcpServers": {"playwright-mcp": {"command": "uvx", "args": ["playwright-mcp"]}}}
    (project / ".mcp.json").write_text(json.dumps(mcp_config))
    return project


def test_project_info_init(mock_project_dir):
    """Test ProjectInfo initialization."""
    with patch("mcp_manager.project_config.detect_project_type", return_value="node"):
        info = ProjectInfo(mock_project_dir)

        assert info.path == mock_project_dir
        assert info.name == "test-project"
        assert info.project_type == "node"
        assert info.has_mcp_config is False


def test_project_info_with_mcp_config(mock_project_with_mcp):
    """Test ProjectInfo with .mcp.json."""
    with patch("mcp_manager.project_config.detect_project_type", return_value="python"):
        info = ProjectInfo(mock_project_with_mcp)

        assert info.has_mcp_config is True
        assert "playwright-mcp" in info.mcp_servers


def test_project_scanner_init():
    """Test ProjectScanner initialization."""
    with (
        patch("mcp_manager.user_config.user_config_dir", return_value="/tmp/test"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        scanner = ProjectScanner()
        assert scanner.user_config is not None


def test_is_project_true(mock_project_dir):
    """Test project detection."""
    scanner = ProjectScanner()

    # Has package.json, should be detected as project
    assert scanner._is_project(mock_project_dir) is True


def test_is_project_false(tmp_path):
    """Test non-project directory."""
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    scanner = ProjectScanner()
    assert scanner._is_project(empty_dir) is False


def test_should_skip_hidden():
    """Test skipping hidden directories."""
    scanner = ProjectScanner()
    assert scanner._should_skip(Path(".hidden")) is True


def test_should_skip_node_modules():
    """Test skipping node_modules."""
    scanner = ProjectScanner()
    assert scanner._should_skip(Path("node_modules")) is True


def test_should_skip_venv():
    """Test skipping virtual environments."""
    scanner = ProjectScanner()
    assert scanner._should_skip(Path(".venv")) is True
    assert scanner._should_skip(Path("venv")) is True


def test_scan_directory_finds_project(mock_project_dir):
    """Test scanning directory finds project."""
    with (
        patch("mcp_manager.project_config.detect_project_type", return_value="node"),
        patch("mcp_manager.user_config.user_config_dir", return_value="/tmp/test"),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        scanner = ProjectScanner()
        projects = scanner.scan_directory(mock_project_dir.parent, recursive=True, max_depth=1)

        assert len(projects) >= 1
        assert any(p.name == "test-project" for p in projects)


def test_scan_directory_recursive(tmp_path):
    """Test recursive scanning."""
    # Create nested project structure
    org1 = tmp_path / "org1"
    org1.mkdir()
    proj1 = org1 / "project1"
    proj1.mkdir()
    (proj1 / "package.json").write_text("{}")

    proj2 = org1 / "project2"
    proj2.mkdir()
    (proj2 / "pyproject.toml").write_text("")

    with patch("mcp_manager.project_config.detect_project_type", return_value="python"):
        scanner = ProjectScanner()
        projects = scanner.scan_directory(tmp_path, recursive=True, max_depth=2)

        assert len(projects) >= 2
        project_names = [p.name for p in projects]
        assert "project1" in project_names
        assert "project2" in project_names


def test_scan_directory_skips_hidden(tmp_path):
    """Test scan skips hidden and build directories."""
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "package.json").write_text("{}")

    scanner = ProjectScanner()
    projects = scanner.scan_directory(tmp_path, recursive=True)

    # Should not find projects in node_modules
    assert all("node_modules" not in str(p.path) for p in projects)


def test_analyze_projects():
    """Test project analysis."""
    mock_projects = [
        MagicMock(project_type="python", has_mcp_config=True, path=Path("/p1")),
        MagicMock(project_type="python", has_mcp_config=False, path=Path("/p2")),
        MagicMock(project_type="node", has_mcp_config=False, path=Path("/p3")),
    ]

    with (
        patch("mcp_manager.user_config.user_config_dir", return_value="/tmp/test"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
    ):
        scanner = ProjectScanner()
        analysis = scanner.analyze_projects(mock_projects)

        assert analysis["total_projects"] == 3
        assert analysis["with_mcp_config"] == 1
        assert analysis["without_mcp_config"] == 2
        assert len(analysis["by_type"]) == 2  # python and node


def test_get_projects_needing_setup():
    """Test finding projects that need setup."""
    mock_projects = [
        MagicMock(project_type="python", has_mcp_config=False, path=Path("/p1")),
        MagicMock(project_type="python", has_mcp_config=True, path=Path("/p2")),
    ]

    with (
        patch("mcp_manager.user_config.user_config_dir", return_value="/tmp/test"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
        patch.object(ProjectScanner, "scan_all_locations", return_value=mock_projects),
    ):
        scanner = ProjectScanner()
        # Mock that python has defaults
        scanner.user_config.config["project_type_defaults"]["python"] = ["playwright-mcp"]

        needs_setup = scanner.get_projects_needing_setup()

        # Should only return /p1 (no MCP config, has defaults)
        assert len(needs_setup) == 1
        assert needs_setup[0].path == Path("/p1")


def test_get_projects_needing_setup_filtered():
    """Test filtering projects by type."""
    mock_projects = [
        MagicMock(project_type="python", has_mcp_config=False, path=Path("/p1")),
        MagicMock(project_type="node", has_mcp_config=False, path=Path("/p2")),
    ]

    with (
        patch("mcp_manager.user_config.user_config_dir", return_value="/tmp/test"),
        patch("pathlib.Path.exists", return_value=False),
        patch("pathlib.Path.mkdir"),
        patch("builtins.open", mock_open()),
        patch.object(ProjectScanner, "scan_all_locations", return_value=mock_projects),
    ):
        scanner = ProjectScanner()
        scanner.user_config.config["project_type_defaults"]["python"] = ["playwright-mcp"]
        scanner.user_config.config["project_type_defaults"]["node"] = ["playwright-mcp"]

        # Filter for python only
        needs_setup = scanner.get_projects_needing_setup(project_type="python")

        assert len(needs_setup) == 1
        assert needs_setup[0].path == Path("/p1")
