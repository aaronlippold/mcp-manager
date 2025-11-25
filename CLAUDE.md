# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MCP Manager is a CLI tool for managing Model Context Protocol (MCP) servers across Claude Desktop, Claude Code, and Cursor IDE. It provides a registry-based approach to install, configure, and manage MCP servers.

## Development Setup

```bash
# Install dependencies
poetry install

# Install pre-commit hooks
pre-commit install

# Run all quality checks
pre-commit run --all-files

# Run tests
poetry run pytest

# Run specific test
poetry run pytest mcp_manager/tests/test_cli.py::test_search_command_with_match -v

# Run tests with output
poetry run pytest -s

# Format code
poetry run ruff format .

# Lint code
poetry run ruff check .

# Fix linting issues
poetry run ruff check . --fix
```

## Architecture

### Core Components

**1. Server Registry (`server_registry.py`)**
- Central registry of MCP servers with metadata
- `MCP_SERVERS` dict contains all available servers
- Each server defined as `MCPServer` Pydantic model with:
  - `description`, `maintainer`, `mcp_config`, `dependencies`
  - `required_config` - list of config requirements
  - `requires_user_input` - whether to prompt for tokens/paths
  - `user_input_prompt` - prompt text for user input

**2. CLI Interface (`cli.py`)**
- Uses Typer for CLI framework, Rich for terminal UI
- Main commands: `search`, `info`, `install`, `uninstall`, `list`
- `config` subgroup: `path`, `set-path`
- `ClientType` enum supports: claude-desktop, claude-code, cursor

**3. Dependency Checker (`dependency_checker.py`)**
- Validates required dependencies before installation
- Checks: Node.js/npm, Docker (+ daemon running)
- Returns tuple: `(all_installed: bool, missing_deps: List[str])`

**4. Testing (`tests/`)**
- Uses pytest with Syrupy for snapshot testing
- Mocks file operations and external dependencies
- CliRunner from Typer for command testing

### Configuration File Locations

The tool manages configs for three clients:

```python
"claude-desktop": "~/Library/Application Support/Claude/claude_desktop_config.json"
"claude-code": "~/.claude.json"
"cursor": "~/.cursor/mcp.json"
```

Custom paths can be set via `~/.mcp_manager_{client}_config`.

### Data Flow

```
User Command
  ↓
CLI (cli.py) - Parse command/options
  ↓
Server Registry - Lookup server info
  ↓
Dependency Checker - Validate requirements
  ↓
Config File - Read existing config
  ↓
Merge - Add/remove server config
  ↓
Write - Save updated JSON
  ↓
Display - Rich formatted output
```

## Server Registration Pattern

Servers support two runtime types:

**npx (Node.js):**
```python
mcp_config=MCPConfig(
    command="npx",
    args=["-y", "@modelcontextprotocol/server-name"],
    env={"ENV_VAR": "value"}
)
dependencies=["Node.js", "npm"]
```

**Docker:**
```python
mcp_config=MCPConfig(
    command="docker",
    args=["run", "-i", "--rm", "image-name"],
    env={"ENV_VAR": "value"}
)
dependencies=["Docker"]
```

**User Input Pattern** (for tokens, paths):
```python
requires_user_input=True,
user_input_prompt="Enter your API key:",
# Token replacement in install command:
# "<YOUR_TOKEN>" → user input in env vars
# "{user_directory}" → user input in args
```

## Adding New Servers to Registry

Edit `server_registry.py`:

1. Add entry to `MCP_SERVERS` dict
2. Use appropriate command type (npx, docker, uvx, etc.)
3. Specify dependencies list
4. Add required_config descriptions
5. If needs user input, add prompt

Example:
```python
"brave-search": MCPServer(
    description="Web search using Brave's Search API",
    maintainer="Brave",
    mcp_config=MCPConfig(
        command="docker",
        args=["run", "-i", "--rm", "-e", "BRAVE_API_KEY", "mcp/brave-search"],
        env={"BRAVE_API_KEY": "<YOUR_TOKEN>"},
    ),
    required_config=["Brave Search API Key"],
    dependencies=["Docker"],
    requires_user_input=True,
    user_input_prompt="Enter your Brave Search API Key:",
),
```

## Code Quality Standards

- **Ruff:** Line length 105, Python 3.9+ target
- **Tests:** Use snapshot testing (Syrupy) for CLI output
- **Pre-commit:** Runs ruff format + check, YAML/TOML validation
- **Type Hints:** Use throughout (Pydantic models, function signatures)

## Known Limitations & Extension Opportunities

### Current Gaps
1. **Limited registry** - Only 6 servers (community has 100+)
2. **No validation** - No command to check for deprecated npx usage
3. **No project configs** - Doesn't support `.mcp.json` in project roots
4. **Registry is hardcoded** - Can't add external/custom registries
5. **No health checks** - Can't test if servers actually work

### Extension Points

**For adding new commands:**
- Add `@app.command()` decorator in `cli.py`
- Use existing helpers from `server_registry.py`
- Follow Rich Console patterns for output
- Add tests in `tests/test_cli.py`

**For adding new dependency types:**
- Extend `dependency_checker.py`
- Add to `check_dependencies()` function
- Follow existing pattern: return `(bool, List[str])`

**For supporting new runtimes:**
- Add to `MCPConfig` validation
- Update dependency checker
- Add example server to registry
- Document in README

## Testing Strategy

```bash
# Snapshot tests capture CLI output
# When output changes intentionally:
poetry run pytest --snapshot-update

# Test individual commands
poetry run pytest -k test_search_command

# Test with verbose output
poetry run pytest -vv

# Coverage report
poetry run pytest --cov=mcp_manager
```

## Release Process

Automated via GitHub Actions (`release.yml`):
- Triggered on version tags
- Builds package with Poetry
- Publishes to PyPI

## Contributing Guidelines

From upstream project:
- GPL-3.0 license - all contributions must comply
- Keep PRs focused (one feature per PR)
- Include tests for new features
- Update README with new commands/servers
- Pass pre-commit hooks before submitting
