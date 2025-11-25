"""Project scanner for discovering and analyzing MCP configurations."""

import json
from pathlib import Path
from typing import Dict, List, Optional

from .project_config import detect_project_type, has_project_config
from .user_config import UserConfig


class ProjectInfo:
    """Information about a discovered project."""

    def __init__(self, path: Path):
        self.path = path
        self.name = path.name
        self.project_type = detect_project_type(path)
        self.has_mcp_config = has_project_config(path)
        self.mcp_servers = self._load_mcp_servers()

    def _load_mcp_servers(self) -> List[str]:
        """Load list of MCP servers from .mcp.json."""
        if not self.has_mcp_config:
            return []

        mcp_file = self.path / ".mcp.json"
        try:
            with open(mcp_file) as f:
                data = json.load(f)
                return list(data.get("mcpServers", {}).keys())
        except Exception:
            return []


class ProjectScanner:
    """Scan directories for projects and analyze MCP configurations."""

    def __init__(self):
        self.user_config = UserConfig()

    def scan_directory(
        self, directory: Path, recursive: bool = True, max_depth: int = 3
    ) -> List[ProjectInfo]:
        """
        Scan a directory for projects.

        Args:
            directory: Directory to scan
            recursive: Whether to scan subdirectories
            max_depth: Maximum depth to recurse

        Returns:
            List of discovered projects
        """
        projects = []

        if not directory.exists() or not directory.is_dir():
            return projects

        # Check if current directory is a project
        if self._is_project(directory):
            projects.append(ProjectInfo(directory))

        # Scan subdirectories if recursive
        if recursive and max_depth > 0:
            try:
                for item in directory.iterdir():
                    if item.is_dir() and not self._should_skip(item):
                        projects.extend(self.scan_directory(item, recursive, max_depth - 1))
            except PermissionError:
                pass

        return projects

    def scan_all_locations(self, recursive: bool = True) -> List[ProjectInfo]:
        """
        Scan all configured project locations.

        Args:
            recursive: Whether to scan subdirectories

        Returns:
            List of all discovered projects
        """
        all_projects = []

        for location in self.user_config.get_project_locations():
            path = Path(location).expanduser().resolve()
            projects = self.scan_directory(path, recursive)
            all_projects.extend(projects)

        return all_projects

    def _is_project(self, directory: Path) -> bool:
        """Check if directory appears to be a project."""
        # Project markers
        markers = [
            "package.json",
            "pyproject.toml",
            "setup.py",
            "Gemfile",
            "go.mod",
            "Cargo.toml",
            ".git",
        ]

        return any((directory / marker).exists() for marker in markers)

    def _should_skip(self, directory: Path) -> bool:
        """Check if directory should be skipped during scan."""
        skip_dirs = {
            "node_modules",
            ".venv",
            "venv",
            ".git",
            "__pycache__",
            ".pytest_cache",
            "dist",
            "build",
            ".tox",
            "vendor",
            "target",  # Rust
        }

        return directory.name in skip_dirs or directory.name.startswith(".")

    def analyze_projects(self, projects: List[ProjectInfo]) -> Dict:
        """
        Analyze discovered projects.

        Args:
            projects: List of projects to analyze

        Returns:
            Analysis summary
        """
        analysis = {
            "total_projects": len(projects),
            "by_type": {},
            "with_mcp_config": 0,
            "without_mcp_config": 0,
            "missing_recommended_servers": [],
        }

        for project in projects:
            # Count by type
            ptype = project.project_type
            if ptype not in analysis["by_type"]:
                analysis["by_type"][ptype] = []
            analysis["by_type"][ptype].append(project)

            # Count MCP configs
            if project.has_mcp_config:
                analysis["with_mcp_config"] += 1
            else:
                analysis["without_mcp_config"] += 1

            # Check if missing recommended servers
            recommended = self.user_config.get_project_type_defaults(ptype)
            if recommended and not project.has_mcp_config:
                analysis["missing_recommended_servers"].append(
                    {
                        "project": project.path,
                        "type": ptype,
                        "recommended": recommended,
                    }
                )

        return analysis

    def get_projects_needing_setup(self, project_type: Optional[str] = None) -> List[ProjectInfo]:
        """
        Get projects that need MCP setup.

        Args:
            project_type: Filter by project type (None = all types)

        Returns:
            List of projects without .mcp.json that have recommended servers
        """
        all_projects = self.scan_all_locations()
        needs_setup = []

        for project in all_projects:
            if project.has_mcp_config:
                continue  # Already set up

            if project_type and project.project_type != project_type:
                continue  # Type filter

            # Check if we have defaults for this type
            defaults = self.user_config.get_project_type_defaults(project.project_type)
            if defaults:
                needs_setup.append(project)

        return needs_setup
