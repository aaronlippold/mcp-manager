"""User configuration management with platformdirs."""

import copy
import json
from pathlib import Path
from typing import Dict, List, Optional

from platformdirs import user_config_dir


class UserConfig:
    """Manage user-level mcp-manager configuration."""

    DEFAULT_CONFIG = {
        "default_client": "claude-code",
        "preferred_pattern": "recommended",
        "check_for_updates": True,
        "update_check_interval_hours": 24,
        "project_locations": [],
        "project_type_defaults": {
            "nuxt": ["playwright-mcp", "brave-search", "github"],
            "vue": ["playwright-mcp", "brave-search", "github"],
            "react": ["playwright-mcp", "brave-search", "github"],
            "python": ["playwright-mcp", "github"],
            "ruby": ["github", "brave-search"],
            "rails": ["github", "brave-search", "postgres"],
            "go": ["github"],
            "rust": ["github"],
            "node": ["playwright-mcp", "github"],
        },
        "runtime_preferences": ["docker", "uvx", "npx"],
        "global_servers_by_client": {
            "claude-code": ["github", "brave-search"],
            "claude-desktop": ["github", "brave-search"],
            "cursor": ["github", "brave-search"],
            "codex": ["github"],
            "cline": ["github"],
            "continue": ["github"],
            "vscode": ["github"],
        },
    }

    def __init__(self):
        self.config_dir = Path(user_config_dir("mcp-manager", appauthor=False))
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        self.config = self.load_config()

    def load_config(self) -> Dict:
        """Load user configuration, creating with defaults if doesn't exist."""
        if self.config_file.exists():
            try:
                with open(self.config_file) as f:
                    user_config = json.load(f)
                    # Merge with defaults (user config takes precedence) - use deep copy!
                    config = copy.deepcopy(self.DEFAULT_CONFIG)
                    config.update(user_config)
                    return config
            except Exception:
                # If error reading, use defaults
                pass

        # First time - create with defaults
        self.save_config(self.DEFAULT_CONFIG)
        return copy.deepcopy(self.DEFAULT_CONFIG)  # Deep copy to prevent mutation

    def save_config(self, config: Optional[Dict] = None):
        """Save configuration to file."""
        if config is None:
            config = self.config

        with open(self.config_file, "w") as f:
            json.dump(config, f, indent=2)

    def add_project_location(self, path: str):
        """Add a project location to scan."""
        expanded = str(Path(path).expanduser().resolve())
        if expanded not in self.config["project_locations"]:
            self.config["project_locations"].append(expanded)
            self.save_config()

    def remove_project_location(self, path: str) -> bool:
        """Remove a project location."""
        expanded = str(Path(path).expanduser().resolve())
        if expanded in self.config["project_locations"]:
            self.config["project_locations"].remove(expanded)
            self.save_config()
            return True
        return False

    def get_project_locations(self) -> List[str]:
        """Get all configured project locations."""
        return self.config.get("project_locations", [])

    def set_project_type_defaults(self, project_type: str, servers: List[str]):
        """Set default servers for a project type."""
        if "project_type_defaults" not in self.config:
            self.config["project_type_defaults"] = {}

        self.config["project_type_defaults"][project_type] = servers
        self.save_config()

    def get_project_type_defaults(self, project_type: str) -> List[str]:
        """Get default servers for a project type."""
        return self.config.get("project_type_defaults", {}).get(project_type, [])

    def set_default_client(self, client: str):
        """Set default MCP client."""
        self.config["default_client"] = client
        self.save_config()

    def get_default_client(self) -> str:
        """Get default client."""
        return self.config.get("default_client", "claude-code")

    def set_preferred_pattern(self, pattern: str):
        """Set preferred organization pattern."""
        self.config["preferred_pattern"] = pattern
        self.save_config()

    def get_preferred_pattern(self) -> str:
        """Get preferred organization pattern."""
        return self.config.get("preferred_pattern", "recommended")

    def get_global_servers_for_client(self, client: str) -> List[str]:
        """Get recommended global servers for a client."""
        defaults = self.config.get("global_servers_by_client", {})
        return defaults.get(client, ["github", "brave-search"])
