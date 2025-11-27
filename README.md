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

### Core Commands
| Command | Description |
|---------|-------------|
| `version` | Show mcp-manager version |
| `search <keyword>` | Search for available MCP servers |
| `info <server-name>` | Display detailed information about a specific server |
| `install --server <name> [--client]` | Install one or more MCP servers (can repeat --server) |
| `uninstall <server-name> [--client]` | Remove an installed server |
| `list [--client] [--show-source]` | List installed servers (optionally show global vs project) |

### Validation & Health
| Command | Description |
|---------|-------------|
| `validate [--client]` | Validate configuration and detect issues |
| `health [--server] [--client]` | Test MCP server connectivity and startup times |

### Project Management
| Command | Description |
|---------|-------------|
| `init [--template] [--force] [--use-defaults]` | Initialize project-specific .mcp.json |
| `setup [--project-dir] [--client]` | Interactive wizard to analyze and optimize MCP setup |
| `scan [--directory] [--recursive]` | Scan directories for projects and analyze MCP configs |
| `apply-defaults [--project-type] [--dry-run\|--execute]` | Bulk apply MCP configurations to projects |

### Configuration
| Command | Description |
|---------|-------------|
| `config path [--client]` | Show current client config file path |
| `config set-path <path> [--client]` | Set a new path for the client config file |

### Registry Management
| Command | Description |
|---------|-------------|
| `registry list` | List all configured registries (builtin, official, custom) |
| `registry add <name> <url> [--auth-key]` | Add a custom MCP registry |
| `registry remove <name>` | Remove a custom registry |

### User Preferences
| Command | Description |
|---------|-------------|
| `user-config show` | Display current user configuration and defaults |
| `user-config add-location <path>` | Add a project directory to scan |
| `user-config remove-location <path>` | Remove a project directory |
| `user-config set-defaults <type> <servers>` | Set default servers for project type (comma-separated) |
| `user-config get-defaults <type>` | Show default servers for project type |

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

### Core Functionality
- 🔍 Smart server discovery and search (15 built-in + 100+ from official registry)
- 🔒 Secure configuration management
- 🔄 Automatic dependency checking (Docker, Node.js, Python/uv)
- 🛡️ Support for 7 MCP clients (Claude Desktop/Code, Cursor, Codex, Cline, Continue, VS Code)
- 📝 Detailed server information and documentation
- 🐍 Python/uvx runtime support (faster, more stable than npx)

### Validation & Health
- ✅ Configuration validation with npx deprecation warnings
- 🏥 Health checks (test connectivity, measure startup times)
- 🔍 Detects missing dependencies and placeholder tokens

### Enterprise & Corporate
- 🏢 Corporate SSL certificate auto-injection (GlobalProtect, Zscaler, custom proxies)
- 🌐 Official MCP registry integration (100+ community servers)
- 📊 Multi-registry support (builtin, official, Smithery, custom)
- 🔐 Secure credential handling

### Project & Team Collaboration
- 📁 Project-specific configurations (.mcp.json)
- 🎯 Interactive setup wizard (analyze, recommend, migrate patterns)
- 📂 Project scanning (find all projects, analyze MCP usage)
- ⚡ Bulk operations (apply defaults to multiple projects)
- 👥 User configuration (project locations, type defaults)
- 🔄 Team-friendly (commit .mcp.json to repos)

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

# Install single server
mcp-manager install --server postgres

# Install multiple servers
mcp-manager install --server github --server brave-search --server playwright-mcp
```

### Project Management Workflow
```bash
# 1. Configure your project locations
mcp-manager user-config add-location ~/github/myorg
mcp-manager user-config add-location ~/projects

# 2. Set defaults for project types
mcp-manager user-config set-defaults nuxt "playwright-mcp,github,brave-search"

# 3. Scan your projects
mcp-manager scan

# 4. See what would be configured
mcp-manager apply-defaults --project-type nuxt --dry-run

# 5. Apply to all projects
mcp-manager apply-defaults --project-type nuxt --execute
```

### Interactive Setup
```bash
# Run setup wizard to optimize your MCP configuration
mcp-manager setup

# Analyze a specific project
mcp-manager setup --project-dir ~/github/myorg/my-project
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
