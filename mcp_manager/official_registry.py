"""Integration with official MCP registry API."""

import json
import os
from functools import lru_cache
from typing import Dict, List, Optional

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

from .server_registry import MCPConfig, MCPServer

OFFICIAL_REGISTRY_URL = "https://registry.modelcontextprotocol.io/v0/servers"


def get_ca_bundle() -> Optional[str]:
    """
    Get CA bundle path respecting corporate certificate configurations.

    Checks in order:
    1. REQUESTS_CA_BUNDLE (requests library standard)
    2. CURL_CA_BUNDLE (curl standard)
    3. SSL_CERT_FILE (OpenSSL standard)
    4. None (use system certs)

    Returns:
        Path to CA bundle or None for system default
    """
    for env_var in ["REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "SSL_CERT_FILE"]:
        cert_path = os.environ.get(env_var)
        if cert_path and os.path.exists(cert_path):
            return cert_path
    return None


@lru_cache(maxsize=1)
def fetch_official_registry(limit: int = 100) -> List[Dict]:
    """
    Fetch servers from official MCP registry (cached).

    Respects corporate SSL certificates via standard environment variables:
    - REQUESTS_CA_BUNDLE
    - CURL_CA_BUNDLE
    - SSL_CERT_FILE

    Args:
        limit: Maximum number of servers to fetch

    Returns:
        List of server data dictionaries
    """
    if not REQUESTS_AVAILABLE:
        return []

    try:
        # Respect corporate certificate bundles
        ca_bundle = get_ca_bundle()
        verify = ca_bundle if ca_bundle else True

        response = requests.get(
            f"{OFFICIAL_REGISTRY_URL}?limit={limit}",
            timeout=10,
            verify=verify
        )
        response.raise_for_status()
        data = response.json()
        return data.get("servers", [])
    except Exception:
        # Fallback to empty list if API unavailable
        return []


def parse_registry_server(server_data: Dict) -> Optional[tuple[str, MCPServer]]:
    """
    Convert official registry format to MCPServer.

    Args:
        server_data: Server data from official registry

    Returns:
        Tuple of (server_name, MCPServer) or None if can't parse
    """
    try:
        server = server_data.get("server", {})
        name = server.get("name", "").split("/")[-1]  # Extract name from qualified name
        description = server.get("description", "")
        repository = server.get("repository", {})
        maintainer = repository.get("url", "Community") if repository else "Community"

        packages = server.get("packages", [])
        remotes = server.get("remotes", [])

        # Try to extract command from packages
        if packages:
            pkg = packages[0]
            registry_type = pkg.get("registryType")
            identifier = pkg.get("identifier", "")

            if registry_type == "oci":  # Docker
                # Extract image name from identifier (e.g., "docker.io/user/image:tag")
                image = identifier.split(":")[ 0]  # Remove tag
                command = "docker"
                args = ["run", "-i", "--rm", image]
                dependencies = ["Docker"]

            elif registry_type == "npm":
                command = "npx"
                args = ["-y", identifier]
                dependencies = ["Node.js", "npm"]

            elif registry_type == "pypi":
                command = "uvx"
                args = [identifier]
                dependencies = ["Python", "uv"]

            else:
                return None

            # Extract environment variables if any
            env_vars = pkg.get("environmentVariables", [])
            env = {}
            for var in env_vars:
                var_name = var.get("name")
                if var_name:
                    env[var_name] = f"<YOUR_{var_name}>"

            return (
                name,
                MCPServer(
                    description=description[:100] if description else "MCP server",  # Truncate long descriptions
                    maintainer=maintainer.split("/")[-2] if "/" in maintainer else "Community",
                    mcp_config=MCPConfig(command=command, args=args, env=env if env else None),
                    dependencies=dependencies,
                ),
            )

        # Try remotes (HTTP endpoints)
        elif remotes:
            # Remote servers not supported yet
            return None

    except Exception:
        return None

    return None


def search_official_registry(keyword: str, limit: int = 50) -> List[tuple[str, MCPServer]]:
    """
    Search official registry for servers matching keyword.

    Args:
        keyword: Search term
        limit: Max results

    Returns:
        List of (server_name, MCPServer) tuples
    """
    if not REQUESTS_AVAILABLE:
        return []

    servers = fetch_official_registry(limit=limit)
    matches = []

    keyword_lower = keyword.lower()

    for server_data in servers:
        server = server_data.get("server", {})
        name = server.get("name", "")
        description = server.get("description", "")

        # Match against name or description
        if keyword_lower in name.lower() or keyword_lower in description.lower():
            parsed = parse_registry_server(server_data)
            if parsed:
                matches.append(parsed)

    return matches
