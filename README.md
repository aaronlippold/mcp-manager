<div align="center">

# MCP Manager

[![Version](https://img.shields.io/badge/version-0.3.0-blue.svg)](https://pypi.org/project/mcp-manager/)
[![Python](https://img.shields.io/badge/python-^3.9-blue.svg)](https://www.python.org/downloads/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Tests](https://github.com/nstebbins/mcp-manager/actions/workflows/test.yml/badge.svg)](https://github.com/nstebbins/mcp-manager/actions/workflows/test.yml)

A CLI tool that makes MCP server management across Claude Desktop, Cursor, and more dead simple.

[Installation](#-installation) • [Quick Start](#-quick-start) • [Available Servers](#-available-servers) • [Supported MCP Clients](#-supported-mcp-clients)

</div>

## 🚀 Quick Start

![MCP Manager Demo](docs/mcp-manager-demo.gif)

## 🛠️ Available Commands

| Command | Description |
|---------|-------------|
| `search <keyword>` | Search for available MCP servers matching the keyword |
| `info <server-name>` | Display detailed information about a specific server |
| `install <server-name> [--client=claude-desktop\|cursor\|claude-code]` | Install an MCP server for a specific client |
| `uninstall <server-name> [--client=claude-desktop\|cursor\|claude-code]` | Remove an installed server |
| `list [--client]` | List all installed MCP servers |
| `validate [--client]` | Validate configuration and detect issues (npx deprecation, missing dependencies) |
| `init [--template] [--force]` | Initialize project-specific .mcp.json configuration |
| `health [--server] [--client]` | Test MCP server health and connectivity |
| `registry list` | List all configured registries (builtin, official, custom) |
| `registry add <name> <url> [--auth-key]` | Add a custom MCP registry |
| `registry remove <name>` | Remove a custom registry |
| `config path [--client=claude-desktop\|cursor\|claude-code]` | Show current client config file path |
| `config set-path <new-path> [--client=claude-desktop\|cursor\|claude-code]` | Set a new path for the client config file |

## 🔌 Available Servers

### Recommended (Docker - Most Stable)
| Server | Description | Dependencies |
|--------|-------------|--------------|
| **github** | GitHub API operations and repository access | Docker |
| **brave-search** | Web search using Brave's Search API | Docker |
| **fetch** | HTTP requests and web content fetching | Docker |
| **git** | Local Git operations and version control | Docker |
| **memory** | Claude's memory management | Docker |

### Fast (Python/uvx - Recommended over npx)
| Server | Description | Dependencies |
|--------|-------------|--------------|
| **playwright-mcp** | Browser automation via Playwright (Python) | Python, uv |
| **memcord** | Privacy-first memory and context management | Python, uv |

### Legacy (npx - Consider Docker/uvx alternatives)
| Server | Description | Dependencies |
|--------|-------------|--------------|
| **playwright** | Browser automation with Playwright (Node.js) | Node.js, npm |
| **filesystem** | File system operations | Node.js, npm |
| **puppeteer** | Browser automation with Puppeteer | Node.js, npm |
| **context7** | Upstash semantic memory and context | Node.js, npm |
| **sqlite** | SQLite database access and queries | Node.js, npm |
| **postgres** | PostgreSQL database operations | Node.js, npm |
| **slack** | Slack workspace integration | Node.js, npm |
| **google-drive** | Google Drive file access | Node.js, npm |

**Note:** Docker and uvx servers provide better stability and faster startup times than npx. Use `mcp-manager validate` to check for deprecated npx usage.

## 👥 Supported MCP Clients

- ✅ **Claude Desktop** - Official Claude desktop application
- ✅ **Claude Code** - Claude Code TUI/CLI
- ✅ **Cursor** - Cursor IDE
- ✅ **Codex** - OpenAI Codex CLI and VS Code extension
- ✅ **Cline** - Cline VS Code extension
- ✅ **Continue** - Continue VS Code extension
- ✅ **VS Code** - Visual Studio Code with Copilot

## 🎯 Features

- 🔍 Smart server discovery and search
- 🔒 Secure configuration management
- 🔄 Automatic dependency checking
- 🛡️ Client-specific installation options
- 📝 Detailed server information and documentation
- ✅ Configuration validation with npx deprecation warnings
- 🏢 Corporate SSL certificate support (GlobalProtect, Zscaler)
- 📁 Project-specific configurations (.mcp.json)
- 🐍 Python/uvx runtime support (faster than npx)
- 🌐 Official MCP registry integration (100+ servers)

## 💻 Installation

For users:
```bash
pip install mcp-manager
```

For developers:
```bash
# Clone the repository
git clone https://github.com/nstebbins/mcp-manager.git
cd mcp-manager

# Install dependencies and development tools
poetry install
pre-commit install  # Install git hooks
```

### Code Quality

We maintain high code quality standards through automated checks:

```bash
# Run all pre-commit hooks
pre-commit run --all-files

# Format code
poetry run ruff format .

# Run linter
poetry run ruff check .

# Run tests
poetry run pytest
```

### 🧪 Testing

The project uses pytest for testing. Run the test suite with:

```bash
poetry run pytest
```

## 📖 Usage Examples

### Validate Your Configuration
```bash
# Check for deprecated npx usage and missing dependencies
mcp-manager validate --client claude-code

# Example output:
# Validating claude-code configuration...
# ✓ Valid JSON syntax
# ✓ Found 4 configured server(s)
# ⚠ Server 'puppeteer' uses deprecated 'npx' runtime
#   → Consider 'playwright-mcp' with uvx (faster, more stable)
# Summary: 1 warning, 0 errors
```

### Initialize Project Configuration
```bash
# Auto-detect project type and create .mcp.json
cd ~/my-python-project
mcp-manager init

# Or specify template
mcp-manager init --template python

# Creates .mcp.json that can be committed to git for team collaboration
```

### Install Servers with Corporate SSL Support
```bash
# Automatically detects and uses corporate certificates
# Supports: SSL_CERT_FILE, REQUESTS_CA_BUNDLE, CURL_CA_BUNDLE
mcp-manager install brave-search --client claude-code

# Works behind GlobalProtect, Zscaler, and other corporate proxies
```

### Search and Install
```bash
# Search for servers
mcp-manager search database

# Get detailed info
mcp-manager info postgres

# Install it
mcp-manager install postgres
```

## 🏢 Corporate Environment Support

This tool automatically handles corporate SSL certificates for users behind:
- GlobalProtect VPN
- Zscaler proxy
- Any corporate proxy with custom CA certificates

The tool checks these environment variables in order:
1. `REQUESTS_CA_BUNDLE` (Python requests standard)
2. `CURL_CA_BUNDLE` (curl standard)
3. `SSL_CERT_FILE` (OpenSSL standard)

SSL certificates are automatically injected into MCP server configurations during installation.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
