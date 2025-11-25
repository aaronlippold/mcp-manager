"""Project-specific MCP configuration support."""

import json
from pathlib import Path
from typing import Dict, Optional


def detect_project_type(project_dir: Path = Path.cwd()) -> str:
    """
    Auto-detect project type from project files.

    Args:
        project_dir: Directory to check (defaults to current)

    Returns:
        Project type: "python", "node", "nuxt", "vue", "ruby", "go", or "minimal"
    """
    # Check for package.json (Node.js projects)
    package_json = project_dir / "package.json"
    if package_json.exists():
        try:
            with open(package_json) as f:
                data = json.load(f)
                deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

                if "nuxt" in deps:
                    return "nuxt"
                elif "vue" in deps or "@vue/cli" in deps:
                    return "vue"
                elif "react" in deps or "next" in deps:
                    return "react"

            return "node"
        except Exception:
            return "node"

    # Check for Python projects
    if (project_dir / "pyproject.toml").exists() or (project_dir / "setup.py").exists():
        return "python"

    # Check for Ruby projects
    if (project_dir / "Gemfile").exists() or (project_dir / "config.ru").exists():
        return "ruby"

    # Check for Go projects
    if (project_dir / "go.mod").exists():
        return "go"

    # Check for Rust projects
    if (project_dir / "Cargo.toml").exists():
        return "rust"

    return "minimal"


def get_project_config(project_dir: Path = Path.cwd()) -> Dict:
    """
    Load .mcp.json from project directory if exists.

    Args:
        project_dir: Directory to check (defaults to current)

    Returns:
        Project MCP config dict (empty if file doesn't exist)
    """
    mcp_file = project_dir / ".mcp.json"

    if mcp_file.exists():
        try:
            with open(mcp_file) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"mcpServers": {}}

    return {"mcpServers": {}}


def has_project_config(project_dir: Path = Path.cwd()) -> bool:
    """
    Check if project has .mcp.json file.

    Args:
        project_dir: Directory to check

    Returns:
        True if .mcp.json exists
    """
    return (project_dir / ".mcp.json").exists()


def get_template_for_project_type(project_type: str) -> Dict:
    """
    Get template configuration for project type.

    Args:
        project_type: Type of project

    Returns:
        Template config dict
    """
    templates = {
        "python": {
            "mcpServers": {
                "playwright-mcp": {
                    "command": "uvx",
                    "args": ["playwright-mcp"]
                }
            }
        },
        "nuxt": {
            "mcpServers": {
                "playwright-mcp": {
                    "command": "uvx",
                    "args": ["playwright-mcp"]
                }
            }
        },
        "vue": {
            "mcpServers": {
                "playwright-mcp": {
                    "command": "uvx",
                    "args": ["playwright-mcp"]
                }
            }
        },
        "react": {
            "mcpServers": {
                "playwright-mcp": {
                    "command": "uvx",
                    "args": ["playwright-mcp"]
                }
            }
        },
        "node": {
            "mcpServers": {
                "playwright-mcp": {
                    "command": "uvx",
                    "args": ["playwright-mcp"]
                }
            }
        },
        "ruby": {
            "mcpServers": {}
        },
        "go": {
            "mcpServers": {}
        },
        "rust": {
            "mcpServers": {}
        },
        "minimal": {
            "mcpServers": {}
        },
    }

    return templates.get(project_type, templates["minimal"])
