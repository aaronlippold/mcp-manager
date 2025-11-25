"""
Server registry containing information about available MCP servers.
Each server entry contains:
- description: A brief description of what the server does
- maintainer: Who maintains this server
- claude_config: The configuration needed for Claude settings file
- required_config: Any additional configuration needed
- dependencies: List of dependencies required
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field


class MCPConfig(BaseModel):
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = None

    model_config = ConfigDict(json_encoders={dict: lambda v: v or None})

    def model_dump(self, **kwargs):
        data = super().model_dump(**kwargs)
        if "env" in data and data["env"] is None:
            del data["env"]
        return data


class MCPServer(BaseModel):
    description: str
    maintainer: str
    mcp_config: MCPConfig
    required_config: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    requires_user_input: bool = False
    user_input_prompt: Optional[str] = None


MCP_SERVERS: Dict[str, MCPServer] = {
    "filesystem": MCPServer(
        description="MCP server for filesystem operations",
        maintainer="Anthropic",
        mcp_config=MCPConfig(
            command="npx",
            args=[
                "-y",
                "@modelcontextprotocol/server-filesystem",
                os.path.expanduser("~/Documents"),  # Default to user's Documents folder
            ],
        ),
        required_config=["Allowed directory paths that the server can access"],
        dependencies=["Node.js", "npm"],
    ),
    "playwright": MCPServer(
        description="MCP server for browser automation with Playwright",
        maintainer="Anthropic",
        mcp_config=MCPConfig(
            command="npx",
            args=["@playwright/mcp@latest"],
            env={"PLAYWRIGHT_DEBUG": "1"},
        ),
        required_config=[],
        dependencies=["Node.js", "npm"],
    ),
    "fetch": MCPServer(
        description="MCP server for making HTTP requests",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="docker",
            args=["run", "-i", "--rm", "mcp/fetch"],
        ),
        required_config=[],
        dependencies=["Docker"],
    ),
    "memory": MCPServer(
        description="MCP server for managing Claude's memory",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="docker",
            args=["run", "-i", "-v", "claude-memory:/app/dist", "--rm", "mcp/memory"],
        ),
        required_config=[],
        dependencies=["Docker"],
    ),
    "git": MCPServer(
        description="MCP server for Git operations",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="docker",
            args=[
                "run",
                "--rm",
                "-i",
                "--mount",
                "type=bind,src={user_directory},dst={user_directory}",
                "mcp/git",
            ],
        ),
        required_config=["Directory path to mount for Git operations"],
        dependencies=["Docker"],
        requires_user_input=True,
        user_input_prompt=(
            "Enter the directory path you want to make available to the MCP Server (absolute path only):"
        ),
    ),
    "github": MCPServer(
        description="MCP server for GitHub operations and API access",
        maintainer="GitHub",
        mcp_config=MCPConfig(
            command="docker",
            args=[
                "run",
                "-i",
                "--rm",
                "-e",
                "GITHUB_PERSONAL_ACCESS_TOKEN",
                "ghcr.io/github/github-mcp-server",
            ],
            env={"GITHUB_PERSONAL_ACCESS_TOKEN": "<YOUR_TOKEN>"},
        ),
        required_config=["GitHub Personal Access Token with desired permissions"],
        dependencies=["Docker"],
        requires_user_input=True,
        user_input_prompt="Enter your GitHub Personal Access Token (create one at https://github.com/settings/tokens):",
    ),
    "brave-search": MCPServer(
        description="Web search using Brave's Search API",
        maintainer="Brave",
        mcp_config=MCPConfig(
            command="docker",
            args=["run", "-i", "--rm", "-e", "BRAVE_API_KEY", "mcp/brave-search"],
            env={"BRAVE_API_KEY": "<YOUR_TOKEN>"},
        ),
        required_config=["Brave Search API Key from https://brave.com/search/api/"],
        dependencies=["Docker"],
        requires_user_input=True,
        user_input_prompt="Enter your Brave Search API Key (get one at https://brave.com/search/api/):",
    ),
    "playwright-mcp": MCPServer(
        description="Browser automation via Playwright (Python/uvx version - faster than npx)",
        maintainer="Community",
        mcp_config=MCPConfig(
            command="uvx",
            args=["playwright-mcp"],
        ),
        required_config=[],
        dependencies=["Python", "uv"],
    ),
    "memcord": MCPServer(
        description="Privacy-first memory management for chat history and context",
        maintainer="Community",
        mcp_config=MCPConfig(
            command="uvx",
            args=["memcord"],
        ),
        required_config=[],
        dependencies=["Python", "uv"],
    ),
    "context7": MCPServer(
        description="Semantic memory and context management by Upstash",
        maintainer="Upstash",
        mcp_config=MCPConfig(
            command="npx",
            args=["-y", "@upstash/context7-mcp@latest"],
            env={
                "UPSTASH_VECTOR_REST_URL": "<YOUR_URL>",
                "UPSTASH_VECTOR_REST_TOKEN": "<YOUR_TOKEN>",
            },
        ),
        required_config=["Upstash Vector REST URL", "Upstash Vector REST Token"],
        dependencies=["Node.js", "npm"],
        requires_user_input=True,
        user_input_prompt="Enter your Upstash Vector REST URL and Token (comma-separated URL,TOKEN):",
    ),
    "sqlite": MCPServer(
        description="Query and manage SQLite databases",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-sqlite"],
        ),
        required_config=[],
        dependencies=["Node.js", "npm"],
    ),
    "postgres": MCPServer(
        description="Query and manage PostgreSQL databases",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-postgres"],
        ),
        required_config=[],
        dependencies=["Node.js", "npm"],
    ),
    "puppeteer": MCPServer(
        description="Browser automation with Puppeteer (Node.js version)",
        maintainer="Anthropic",
        mcp_config=MCPConfig(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-puppeteer"],
        ),
        required_config=[],
        dependencies=["Node.js", "npm"],
    ),
    "slack": MCPServer(
        description="Slack workspace integration and messaging",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-slack"],
            env={"SLACK_BOT_TOKEN": "<YOUR_TOKEN>"},
        ),
        required_config=["Slack Bot Token"],
        dependencies=["Node.js", "npm"],
        requires_user_input=True,
        user_input_prompt="Enter your Slack Bot Token (create app at https://api.slack.com/apps):",
    ),
    "google-drive": MCPServer(
        description="Google Drive file access and management",
        maintainer="MCP",
        mcp_config=MCPConfig(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-gdrive"],
        ),
        required_config=["Google Drive OAuth credentials"],
        dependencies=["Node.js", "npm"],
    ),
}


def get_server_info(server_name: str) -> Optional[MCPServer]:
    """
    Get information about a specific server.

    Args:
        server_name: Name of the server to look up

    Returns:
        Server information if found, None otherwise
    """
    return MCP_SERVERS.get(server_name)


def search_servers(keyword: str) -> List[str]:
    """
    Search for servers matching the given keyword.

    Args:
        keyword: Search term to match against server names and descriptions

    Returns:
        List of matching server names
    """
    keyword = keyword.lower()
    matches = []

    for name, info in MCP_SERVERS.items():
        if keyword in name.lower() or keyword in info.description.lower():
            matches.append(name)

    return matches


def get_mcp_config(server_name: str) -> Optional[Dict]:
    """
    Get the MCP configuration for a specific server.

    Args:
        server_name: Name of the server to get config for

    Returns:
        MCP configuration dictionary if found, None otherwise
    """
    server_info = get_server_info(server_name)
    if not server_info:
        return None
    return server_info.mcp_config.model_dump(exclude_none=True)


def get_ssl_env_vars() -> Dict[str, str]:
    """
    Get SSL certificate environment variables for corporate proxy support.

    Returns dict of SSL-related env vars to pass to MCP servers.
    This ensures servers work behind GlobalProtect, Zscaler, etc.

    Checks:
    - SSL_CERT_FILE (OpenSSL standard)
    - REQUESTS_CA_BUNDLE (Python requests)
    - CURL_CA_BUNDLE (curl standard)
    - NODE_EXTRA_CA_CERTS (Node.js)

    Returns:
        Dict of SSL env vars to inject into server config
    """
    ssl_env = {}

    # Check for corporate certificate bundles
    for env_var in ["SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"]:
        value = os.environ.get(env_var)
        if value and os.path.exists(value):
            ssl_env[env_var] = value

    # Add NODE_EXTRA_CA_CERTS for Node.js servers (npx)
    # Node.js doesn't use SSL_CERT_FILE, needs NODE_EXTRA_CA_CERTS
    if os.environ.get("SSL_CERT_FILE") and os.path.exists(os.environ["SSL_CERT_FILE"]):
        ssl_env["NODE_EXTRA_CA_CERTS"] = os.environ["SSL_CERT_FILE"]

    return ssl_env


def get_config_path(client: str = "claude-desktop") -> Path:
    """
    Get the config file path for the specified client.

    Supported clients:
    - claude-desktop: Claude Desktop app
    - claude-code: Claude Code TUI
    - cursor: Cursor IDE
    - codex: OpenAI Codex CLI/VS Code
    - cline: Cline VS Code extension
    - continue: Continue VS Code extension
    - vscode: VS Code with Copilot (user settings)
    """
    # Check for custom path
    custom_path_file = Path(os.path.expanduser(f"~/.mcp_manager_{client}_config"))
    if custom_path_file.exists():
        with custom_path_file.open() as f:
            return Path(f.read().strip())

    # Return default path based on client
    client_paths = {
        "cursor": "~/.cursor/mcp.json",
        "claude-code": "~/.claude.json",
        "claude-desktop": "~/Library/Application Support/Claude/claude_desktop_config.json",
        "codex": "~/.codex/config.toml",
        "cline": "~/Documents/Cline/MCP/mcp.json",
        "continue": "~/.continue/config.json",
        "vscode": "~/Library/Application Support/Code/User/settings.json",
    }

    path = client_paths.get(client, client_paths["claude-desktop"])
    return Path(os.path.expanduser(path))


def get_installed_servers(client: str = "claude-desktop") -> List[Dict[str, Union[str, Dict]]]:
    """
    Get list of installed MCP servers from client config.
    """
    installed = []
    config_file = get_config_path(client)

    if config_file.exists():
        with open(config_file, "r") as f:
            try:
                config = json.load(f)
                mcp_servers = config.get("mcpServers", {})

                for name, server_config in mcp_servers.items():
                    server_info = get_server_info(name)
                    if server_info:
                        installed.append(
                            {
                                "name": name,
                                "description": server_info.description,
                                "maintainer": server_info.maintainer,
                                "config": server_config,
                            }
                        )
            except json.JSONDecodeError:
                pass

    return installed
