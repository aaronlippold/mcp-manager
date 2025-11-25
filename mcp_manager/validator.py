"""Configuration validation module for MCP Manager."""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .dependency_checker import check_dependencies
from .server_registry import get_config_path, get_server_info


class ValidationResult:
    """Result of a validation check."""

    def __init__(self):
        self.warnings: List[Dict] = []
        self.errors: List[Dict] = []
        self.info: List[Dict] = []
        self.servers_checked = 0

    def add_warning(self, message: str, server: Optional[str] = None, recommendation: Optional[str] = None):
        """Add a warning."""
        self.warnings.append({"message": message, "server": server, "recommendation": recommendation})

    def add_error(self, message: str, server: Optional[str] = None, fix: Optional[str] = None):
        """Add an error."""
        self.errors.append({"message": message, "server": server, "fix": fix})

    def add_info(self, message: str, server: Optional[str] = None):
        """Add informational message."""
        self.info.append({"message": message, "server": server})

    @property
    def is_healthy(self) -> bool:
        """Check if validation passed without errors."""
        return len(self.errors) == 0


class ConfigValidator:
    """Validates MCP configuration files."""

    def __init__(self, client: str = "claude-desktop"):
        self.client = client
        self.config_path = get_config_path(client)
        self.result = ValidationResult()

    def validate(self) -> ValidationResult:
        """Run all validation checks."""
        self._check_file_exists()
        if self.config_path.exists():
            self._check_valid_json()
            self._check_has_mcp_servers()
            self._check_deprecated_runtimes()
            self._check_dependencies()
            self._check_env_vars()

        return self.result

    def _check_file_exists(self):
        """Check if config file exists."""
        if not self.config_path.exists():
            self.result.add_error(
                f"Config file not found: {self.config_path}",
                fix=f"Create config file or run Claude {self.client} to initialize it"
            )

    def _check_valid_json(self):
        """Check if config is valid JSON."""
        try:
            with open(self.config_path) as f:
                json.load(f)
            self.result.add_info(f"Valid JSON syntax")
        except json.JSONDecodeError as e:
            self.result.add_error(
                f"Invalid JSON syntax: {str(e)}",
                fix="Fix JSON syntax errors in config file"
            )

    def _check_has_mcp_servers(self):
        """Check if config has mcpServers section."""
        try:
            with open(self.config_path) as f:
                config = json.load(f)

            if "mcpServers" not in config:
                self.result.add_warning(
                    "No 'mcpServers' section in config",
                    recommendation="Add mcpServers section to use MCP servers"
                )
            elif not config["mcpServers"]:
                self.result.add_info("mcpServers section exists but is empty")
            else:
                self.result.servers_checked = len(config["mcpServers"])
                self.result.add_info(f"Found {self.result.servers_checked} configured server(s)")
        except Exception:
            pass

    def _check_deprecated_runtimes(self):
        """Check for deprecated npx usage and suggest alternatives."""
        try:
            with open(self.config_path) as f:
                config = json.load(f)

            for name, server_config in config.get("mcpServers", {}).items():
                command = server_config.get("command")

                if command == "npx":
                    alternative = self._suggest_alternative(name)
                    self.result.add_warning(
                        f"Server '{name}' uses deprecated 'npx' runtime",
                        server=name,
                        recommendation=alternative
                    )
        except Exception:
            pass

    def _suggest_alternative(self, server_name: str) -> str:
        """Suggest Docker or uvx alternative for npx servers."""
        # Check if we have this server in registry
        server_info = get_server_info(server_name)

        if server_name == "playwright" or server_name == "puppeteer":
            return "Consider 'playwright-mcp' with uvx (faster, more stable)"
        elif server_name in ["brave-search", "github"]:
            return "Consider Docker version (more stable, faster startup)"
        elif server_info:
            # We know about it
            cmd = server_info.mcp_config.command
            if cmd == "docker":
                return f"Docker version available (use: mcp-manager install {server_name})"
            elif cmd == "uvx":
                return f"uvx version available (use: mcp-manager install {server_name})"

        return "Consider Docker or uvx alternatives if available (npx has known timeout/spawn issues)"

    def _check_dependencies(self):
        """Check if dependencies are installed for configured servers."""
        try:
            with open(self.config_path) as f:
                config = json.load(f)

            # Track which dependencies we've checked
            checked_runtimes = set()

            for name, server_config in config.get("mcpServers", {}).items():
                command = server_config.get("command")

                if command in checked_runtimes:
                    continue

                # Check if runtime is available
                if command == "docker":
                    from .dependency_checker import check_docker
                    installed, missing = check_docker()
                    if not installed:
                        self.result.add_error(
                            f"Docker required but not available: {', '.join(missing)}",
                            server=name,
                            fix="Install Docker Desktop or ensure Docker daemon is running"
                        )
                    checked_runtimes.add("docker")

                elif command == "npx":
                    from .dependency_checker import check_nodejs_npm
                    installed, missing = check_nodejs_npm()
                    if not installed:
                        self.result.add_error(
                            f"Node.js/npm required but not available: {', '.join(missing)}",
                            server=name,
                            fix="Install Node.js from https://nodejs.org/"
                        )
                    checked_runtimes.add("npx")

                elif command == "uvx":
                    from .dependency_checker import check_uv
                    installed, missing = check_uv()
                    if not installed:
                        self.result.add_error(
                            f"uv/uvx required but not available: {', '.join(missing)}",
                            server=name,
                            fix="Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
                        )
                    checked_runtimes.add("uvx")

        except Exception:
            pass

    def _check_env_vars(self):
        """Check if required environment variables are set."""
        try:
            with open(self.config_path) as f:
                config = json.load(f)

            for name, server_config in config.get("mcpServers", {}).items():
                env = server_config.get("env", {})

                for key, value in env.items():
                    # Check if value is still placeholder
                    if isinstance(value, str) and ("<YOUR" in value or "{user_" in value.lower()):
                        self.result.add_warning(
                            f"Server '{name}' has placeholder value for {key}",
                            server=name,
                            recommendation=f"Set actual value for {key} environment variable"
                        )
        except Exception:
            pass
