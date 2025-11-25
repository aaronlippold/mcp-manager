"""Setup helper for recommended MCP configuration patterns."""

import json
from pathlib import Path
from typing import Dict, Optional

from platformdirs import user_config_dir

from .server_registry import get_config_path

# Organization patterns we support
ORGANIZATION_PATTERNS = {
    "recommended": {
        "name": "Recommended: Minimal Global + Project-Specific",
        "description": "2-3 universal servers globally, project-specific in .mcp.json",
        "global_servers": ["github", "brave-search"],
        "use_project_configs": True,
        "pros": [
            "Fast startup (only loads what you need)",
            "Team collaboration (commit .mcp.json)",
            "Resource efficient",
        ],
        "cons": [
            "Need to set up .mcp.json per project",
        ],
    },
    "global_only": {
        "name": "All Global (Traditional)",
        "description": "All servers in global config, available everywhere",
        "global_servers": None,  # User decides
        "use_project_configs": False,
        "pros": [
            "Simple - one config file",
            "All servers always available",
        ],
        "cons": [
            "Slow startup (loads all servers)",
            "Uses more resources",
            "Can't share project-specific needs with team",
        ],
    },
    "project_only": {
        "name": "All Project-Specific",
        "description": "Empty global config, everything in project .mcp.json",
        "global_servers": [],
        "use_project_configs": True,
        "pros": [
            "Maximum control per project",
            "Zero global overhead",
        ],
        "cons": [
            "Duplication across projects",
            "Must set up every project",
        ],
    },
}


class SetupHelper:
    """Help users analyze and optimize their MCP configuration."""

    def __init__(self, client: str = "claude-desktop"):
        self.client = client
        self.config_path = get_config_path(client)
        self.user_preference = None  # Will be set after user chooses

    def analyze_current_config(self) -> Dict:
        """
        Analyze current configuration.

        Returns:
            Dict with current state analysis
        """
        analysis = {
            "total_servers": 0,
            "servers_by_runtime": {"docker": [], "uvx": [], "uv": [], "npx": []},
            "all_servers": [],
            "has_project_config": False,
            "detected_pattern": None,
            "config_exists": self.config_path.exists(),
        }

        if not self.config_path.exists():
            return analysis

        try:
            with open(self.config_path) as f:
                config = json.load(f)

            servers = config.get("mcpServers", {})
            analysis["total_servers"] = len(servers)

            for name, server_config in servers.items():
                command = server_config.get("command", "unknown")
                analysis["all_servers"].append(name)

                if command in analysis["servers_by_runtime"]:
                    analysis["servers_by_runtime"][command].append(name)
                else:
                    analysis["servers_by_runtime"]["other"] = analysis["servers_by_runtime"].get(
                        "other", []
                    )
                    analysis["servers_by_runtime"]["other"].append(name)

            # Check for project config in current directory
            from .project_config import has_project_config

            analysis["has_project_config"] = has_project_config()

            # Detect current pattern
            analysis["detected_pattern"] = self._detect_pattern(analysis)

        except Exception:
            pass

        return analysis

    def _detect_pattern(self, analysis: Dict) -> str:
        """Detect which pattern user is currently using."""
        total = analysis["total_servers"]
        has_project = analysis["has_project_config"]

        # Check most specific patterns first
        if total == 0 and has_project:
            return "project_only"
        elif total > 0 and not has_project:
            return "global_only"
        elif total <= 3 and has_project:
            return "recommended"  # Minimal global + project
        else:
            return "custom"  # Mixed or unclear

    def calculate_pattern_match(self, pattern_name: str) -> Dict:
        """
        Calculate how close current config is to a specific pattern.

        Args:
            pattern_name: Pattern to compare against

        Returns:
            Dict with match score and differences
        """
        analysis = self.analyze_current_config()

        match_score = 0
        differences = []

        if pattern_name == "recommended":
            # Check global server count
            if analysis["total_servers"] <= 3:
                match_score += 30
            else:
                differences.append(
                    f"You have {analysis['total_servers']} global servers (recommended: 2-3)"
                )

            # Check for project configs
            if analysis["has_project_config"]:
                match_score += 30
            else:
                differences.append(
                    "No project .mcp.json found (recommended for project-specific servers)"
                )

            # Check runtime quality (Docker/uvx preferred)
            npx_count = len(analysis["servers_by_runtime"]["npx"])
            if npx_count == 0:
                match_score += 40
            else:
                differences.append(f"{npx_count} servers using npx (Docker/uvx recommended)")

        elif pattern_name == "global_only":
            if not analysis["has_project_config"]:
                match_score += 50
            else:
                differences.append("You have .mcp.json but pattern is global-only")

            if analysis["total_servers"] > 0:
                match_score += 50
            else:
                differences.append("No servers configured globally")

        elif pattern_name == "project_only":
            if analysis["total_servers"] == 0:
                match_score += 50
            else:
                differences.append(
                    f"You have {analysis['total_servers']} global servers (project-only uses 0)"
                )

            if analysis["has_project_config"]:
                match_score += 50
            else:
                differences.append("No .mcp.json in current directory")

        return {
            "pattern": pattern_name,
            "match_score": match_score,  # 0-100
            "differences": differences,
            "current_analysis": analysis,
        }

    def get_migration_preview(self, target_pattern: str) -> Dict:
        """
        Show what would change if migrating to target pattern.

        Args:
            target_pattern: Pattern name to migrate to

        Returns:
            Dict showing current vs proposed state
        """
        current = self.analyze_current_config()

        preview = {
            "pattern": target_pattern,
            "changes": [],
            "steps": [],
        }

        if target_pattern == "recommended":
            # Show what would move to global
            recommended_global = ["github", "brave-search"]
            current_global = set(current["all_servers"])
            to_move_project = [s for s in current_global if s not in recommended_global]

            if to_move_project:
                preview["changes"].append(
                    f"Move {len(to_move_project)} servers from global → project .mcp.json"
                )
                preview["steps"].append(
                    {
                        "action": "move_to_project",
                        "servers": to_move_project,
                    }
                )

            missing_global = [s for s in recommended_global if s not in current_global]
            if missing_global:
                preview["changes"].append(f"Add {len(missing_global)} recommended global servers")
                preview["steps"].append(
                    {
                        "action": "add_global",
                        "servers": missing_global,
                    }
                )

            # Show npx migrations
            npx_servers = current["servers_by_runtime"]["npx"]
            if npx_servers:
                preview["changes"].append(f"Migrate {len(npx_servers)} npx servers to Docker/uvx")
                preview["steps"].append(
                    {
                        "action": "migrate_runtime",
                        "servers": npx_servers,
                        "from": "npx",
                        "to": "docker/uvx",
                    }
                )

        return preview

    def save_preference(self, pattern_name: str):
        """
        Save user's preferred organization pattern using platformdirs.

        Args:
            pattern_name: Pattern user chose
        """
        config_dir = Path(user_config_dir("mcp-manager", appauthor=False))
        config_dir.mkdir(parents=True, exist_ok=True)
        preference_file = config_dir / "pattern_preference.json"

        with open(preference_file, "w") as f:
            json.dump(
                {
                    "pattern": pattern_name,
                    "client": self.client,
                },
                f,
            )

        self.user_preference = pattern_name

    def get_saved_preference(self) -> Optional[str]:
        """Load user's saved pattern preference."""
        config_dir = Path(user_config_dir("mcp-manager", appauthor=False))
        preference_file = config_dir / "pattern_preference.json"

        if not preference_file.exists():
            return None

        try:
            with open(preference_file) as f:
                data = json.load(f)
                return data.get("pattern")
        except Exception:
            return None
