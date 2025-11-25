"""Tests for dependency checker module."""

import subprocess
from unittest.mock import patch

import pytest

from mcp_manager.dependency_checker import check_dependencies, check_docker, check_nodejs_npm, check_uv


def test_check_nodejs_npm_both_installed():
    """Test when both Node.js and npm are installed."""
    with patch("shutil.which", return_value="/usr/bin/node"):
        installed, missing = check_nodejs_npm()
        assert installed is True
        assert len(missing) == 0


def test_check_nodejs_npm_missing():
    """Test when Node.js and npm are missing."""
    with patch("shutil.which", return_value=None):
        installed, missing = check_nodejs_npm()
        assert installed is False
        assert "Node.js" in missing
        assert "npm" in missing


def test_check_docker_installed_and_running():
    """Test when Docker is installed and running."""
    with patch("shutil.which", return_value="/usr/bin/docker"), \
         patch("subprocess.run"):
        installed, missing = check_docker()
        assert installed is True
        assert len(missing) == 0


def test_check_docker_not_installed():
    """Test when Docker is not installed."""
    with patch("shutil.which", return_value=None):
        installed, missing = check_docker()
        assert installed is False
        assert "Docker" in missing


def test_check_docker_daemon_not_running():
    """Test when Docker installed but daemon not running."""
    with patch("shutil.which", return_value="/usr/bin/docker"), \
         patch("subprocess.run", side_effect=subprocess.CalledProcessError(1, "docker")):
        installed, missing = check_docker()
        assert installed is False
        assert "Docker daemon" in missing[0]


def test_check_uv_installed():
    """Test when uvx is installed and working."""
    with patch("shutil.which", return_value="/usr/bin/uvx"), \
         patch("subprocess.run"):
        installed, missing = check_uv()
        assert installed is True
        assert len(missing) == 0


def test_check_uv_not_installed():
    """Test when uvx is not installed."""
    with patch("shutil.which", return_value=None):
        installed, missing = check_uv()
        assert installed is False
        assert "uv" in missing[0]


def test_check_uv_installed_but_broken():
    """Test when uvx installed but not working."""
    with patch("shutil.which", return_value="/usr/bin/uvx"), \
         patch("subprocess.run", side_effect=subprocess.CalledProcessError(1, "uvx")):
        installed, missing = check_uv()
        assert installed is False
        assert "not working" in missing[0]


def test_check_dependencies_nodejs():
    """Test checking Node.js dependencies."""
    with patch("shutil.which", return_value="/usr/bin/node"):
        installed, missing = check_dependencies(["Node.js", "npm"])
        assert installed is True
        assert len(missing) == 0


def test_check_dependencies_docker():
    """Test checking Docker dependency."""
    with patch("shutil.which", return_value="/usr/bin/docker"), \
         patch("subprocess.run"):
        installed, missing = check_dependencies(["Docker"])
        assert installed is True


def test_check_dependencies_uv():
    """Test checking uv/uvx dependencies."""
    with patch("shutil.which", return_value="/usr/bin/uvx"), \
         patch("subprocess.run"):
        installed, missing = check_dependencies(["Python", "uv", "uvx"])
        assert installed is True
        # Should only check once even though 3 deps listed
        assert len(missing) == 0


def test_check_dependencies_mixed():
    """Test checking multiple dependency types."""
    def mock_which(cmd):
        if cmd in ["docker", "node", "npm", "uvx"]:
            return f"/usr/bin/{cmd}"
        return None

    with patch("shutil.which", side_effect=mock_which), \
         patch("subprocess.run"):
        installed, missing = check_dependencies(["Docker", "Node.js", "npm", "Python", "uv"])
        assert installed is True
        assert len(missing) == 0


def test_check_dependencies_all_missing():
    """Test when all dependencies are missing."""
    with patch("shutil.which", return_value=None):
        installed, missing = check_dependencies(["Docker", "Node.js", "Python"])
        assert installed is False
        assert len(missing) > 0


def test_check_dependencies_deduplication():
    """Test that duplicate dependencies are only checked once."""
    with patch("shutil.which", return_value="/usr/bin/node"):
        installed, missing = check_dependencies(["Node.js", "npm", "Node.js", "npm"])
        assert installed is True
        # Should only check once, not fail from duplicate


def test_check_uv_timeout():
    """Test when uvx check times out."""
    with patch("shutil.which", return_value="/usr/bin/uvx"), \
         patch("subprocess.run", side_effect=subprocess.TimeoutExpired("uvx", 5)):
        installed, missing = check_uv()
        assert installed is False
        assert "not working" in missing[0]
