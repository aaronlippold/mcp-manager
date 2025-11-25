"""Health checking for MCP servers."""

import json
import os
import subprocess
import time
from typing import Dict, List, Tuple

from .dependency_checker import check_dependencies
from .server_registry import get_config_path


class HealthChecker:
    """Check MCP server health and connectivity."""

    def __init__(self, client: str = "claude-desktop"):
        self.client = client
        self.config_path = get_config_path(client)

    def test_all_servers(self) -> List[Dict]:
        """
        Test all configured servers.

        Returns:
            List of health check results
        """
        results = []

        if not self.config_path.exists():
            return results

        try:
            with open(self.config_path) as f:
                config = json.load(f)

            for name, server_config in config.get("mcpServers", {}).items():
                result = self.test_server(name, server_config)
                results.append(result)

        except Exception:
            pass

        return results

    def test_server(self, name: str, config: Dict) -> Dict:
        """
        Test a single MCP server.

        Args:
            name: Server name
            config: Server configuration

        Returns:
            Health check result dict
        """
        result = {
            "name": name,
            "status": "unknown",
            "checks": [],
            "startup_time": None,
            "error": None
        }

        command = config.get("command")
        args = config.get("args", [])
        env_config = config.get("env", {})

        # Check 1: Runtime available
        runtime_ok, runtime_msg = self._check_runtime(command)
        result["checks"].append(("Runtime available", runtime_ok, runtime_msg))

        if not runtime_ok:
            result["status"] = "error"
            result["error"] = runtime_msg
            return result

        # Check 2: Env vars set (skip placeholders)
        for key, value in env_config.items():
            if isinstance(value, str) and not ("<YOUR" in value or "{user_" in value.lower()):
                result["checks"].append((f"Env: {key}", True, "Set"))
            else:
                result["checks"].append((f"Env: {key}", False, "Placeholder value"))

        # Check 3: Test initialization and measure startup time
        try:
            startup_time = self._test_initialize(command, args, env_config)
            result["startup_time"] = startup_time
            result["checks"].append(("Server responds", True, f"{startup_time}ms"))
            result["status"] = "healthy"
        except Exception as e:
            result["checks"].append(("Server responds", False, str(e)))
            result["status"] = "error"
            result["error"] = str(e)

        return result

    def _check_runtime(self, command: str) -> Tuple[bool, str]:
        """Check if runtime is available."""
        if command == "docker":
            from .dependency_checker import check_docker
            installed, missing = check_docker()
            if not installed:
                return False, f"Missing: {', '.join(missing)}"
            return True, "Docker running"

        elif command == "npx":
            from .dependency_checker import check_nodejs_npm
            installed, missing = check_nodejs_npm()
            if not installed:
                return False, f"Missing: {', '.join(missing)}"
            return True, "Node.js/npm available"

        elif command == "uvx":
            from .dependency_checker import check_uv
            installed, missing = check_uv()
            if not installed:
                return False, f"Missing: {', '.join(missing)}"
            return True, "uvx available"

        elif command == "uv":
            from .dependency_checker import check_uv
            installed, missing = check_uv()
            if not installed:
                return False, f"Missing: {', '.join(missing)}"
            return True, "uv available"

        else:
            return False, f"Unknown command: {command}"

    def _test_initialize(self, command: str, args: List[str], env_config: Dict) -> int:
        """
        Send MCP initialize request and measure response time.

        Args:
            command: Command to run (docker, npx, uvx)
            args: Command arguments
            env_config: Environment variables

        Returns:
            Startup time in milliseconds

        Raises:
            Exception if server fails to respond
        """
        init_msg = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "mcp-manager-health", "version": "1.0"}
            }
        })

        # Merge env vars
        env = {**os.environ, **env_config}

        start = time.time()

        try:
            result = subprocess.run(
                [command] + args,
                input=init_msg.encode(),
                capture_output=True,
                timeout=10,
                env=env
            )
        except subprocess.TimeoutExpired:
            raise Exception("Server timeout after 10s")

        elapsed = int((time.time() - start) * 1000)

        if result.returncode != 0:
            stderr = result.stderr.decode()[:200] if result.stderr else "Unknown error"
            raise Exception(f"Exit code {result.returncode}: {stderr}")

        # Validate JSON response
        try:
            response = json.loads(result.stdout)
            if "result" not in response:
                raise Exception("No 'result' in response")
        except json.JSONDecodeError as e:
            stdout_preview = result.stdout.decode()[:100] if result.stdout else ""
            raise Exception(f"Invalid JSON: {stdout_preview}")

        return elapsed
