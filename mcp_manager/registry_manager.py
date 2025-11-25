"""Multi-registry support for MCP servers."""

import json
from pathlib import Path
from typing import Dict, List, Optional

from platformdirs import user_config_dir

try:
    import requests

    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

from .official_registry import get_ca_bundle


class RegistryManager:
    """Manage multiple MCP server registries."""

    def __init__(self):
        config_dir = Path(user_config_dir("mcp-manager", appauthor=False))
        config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = config_dir / "registries.json"
        self.registries = self.load_registries()

    def load_registries(self) -> Dict[str, Dict]:
        """Load configured registries with defaults."""
        default = {
            "builtin": {"type": "builtin", "enabled": True, "description": "Built-in curated servers"},
            "official": {
                "type": "api",
                "url": "https://registry.modelcontextprotocol.io/v0/servers",
                "enabled": True,
                "description": "Official MCP registry (100+ community servers)",
            },
        }

        if self.config_file.exists():
            try:
                with open(self.config_file) as f:
                    custom = json.load(f)
                    default.update(custom)
            except (json.JSONDecodeError, IOError):
                pass

        return default

    def save_registries(self):
        """Save registry configuration."""
        # Only save non-default registries
        to_save = {
            name: config
            for name, config in self.registries.items()
            if name not in ["builtin", "official"]
        }

        with open(self.config_file, "w") as f:
            json.dump(to_save, f, indent=2)

    def add_registry(self, name: str, url: str, auth_key: Optional[str] = None, description: str = ""):
        """Add a custom registry."""
        self.registries[name] = {
            "type": "api",
            "url": url,
            "auth_key": auth_key,
            "enabled": True,
            "description": description or f"Custom registry: {url}",
        }
        self.save_registries()

    def remove_registry(self, name: str) -> bool:
        """Remove a custom registry. Returns True if removed."""
        if name in ["builtin", "official"]:
            return False  # Can't remove defaults

        if name in self.registries:
            del self.registries[name]
            self.save_registries()
            return True

        return False

    def get_enabled_registries(self) -> Dict[str, Dict]:
        """Get all enabled registries."""
        return {name: config for name, config in self.registries.items() if config.get("enabled", True)}

    def fetch_from_registry(
        self, registry_name: str, search_query: str = "", limit: int = 50
    ) -> List[Dict]:
        """
        Fetch servers from a specific registry.

        Args:
            registry_name: Name of registry
            search_query: Optional search filter
            limit: Max results

        Returns:
            List of server data
        """
        registry = self.registries.get(registry_name)
        if not registry:
            return []

        if registry["type"] == "builtin":
            from .server_registry import MCP_SERVERS, search_servers

            if search_query:
                matches = search_servers(search_query)
                return [(name, MCP_SERVERS[name]) for name in matches]
            return [(name, server) for name, server in MCP_SERVERS.items()]

        elif registry["type"] == "api":
            return self._fetch_from_api(registry, search_query, limit)

        return []

    def _fetch_from_api(self, registry: Dict, query: str, limit: int) -> List[Dict]:
        """Fetch from API-based registry with SSL support."""
        if not REQUESTS_AVAILABLE:
            return []

        try:
            headers = {}
            if registry.get("auth_key"):
                headers["Authorization"] = f"Bearer {registry['auth_key']}"

            # Respect corporate SSL certificates
            ca_bundle = get_ca_bundle()
            verify = ca_bundle if ca_bundle else True

            params = {"limit": limit}
            if query:
                params["q"] = query

            response = requests.get(
                registry["url"], headers=headers, params=params, timeout=10, verify=verify
            )
            response.raise_for_status()
            return response.json().get("servers", [])

        except Exception:
            return []
