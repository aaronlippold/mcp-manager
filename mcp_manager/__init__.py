"""MCP Manager - A CLI tool for managing MCP servers."""

try:
    from importlib.metadata import version

    __version__ = version("mcp-manager")
except Exception:
    # Fallback for development
    __version__ = "0.3.0"
