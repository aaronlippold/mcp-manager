# MCP Manager Contribution Plan

**Contributor:** Aaron Lippold (@aaronlippold)
**Organization:** Aegir Systems
**Date:** 2025-11-25

## Overview

Planning incremental PRs to add missing functionality to `mcp-manager` based on real-world usage experience.

## Current State Analysis

### Strengths
- ✅ Clean Python codebase with Pydantic models
- ✅ Good test coverage with pytest
- ✅ Poetry for dependency management
- ✅ Pre-commit hooks for code quality
- ✅ Supports 3 clients (Claude Desktop, Claude Code, Cursor)
- ✅ Docker support already exists (fetch, git, github, memory)

### Gaps Found
- ❌ Only 6 servers in registry (community has 100s)
- ❌ Missing popular servers (brave-search, playwright-mcp Python version, etc.)
- ❌ No validation/health check commands
- ❌ No npx detection/warnings
- ❌ No project-specific `.mcp.json` support
- ❌ No template/init functionality

## Proposed PRs (Incremental)

### PR #1: Add Missing Community Servers ⭐
**Priority:** HIGH
**Complexity:** LOW
**Impact:** IMMEDIATE VALUE

**What:**
Add commonly-used servers to `MCP_SERVERS` registry:

```python
"brave-search": MCPServer(
    description="Web search using Brave's Search API",
    maintainer="Brave",
    mcp_config=MCPConfig(
        command="docker",
        args=["run", "-i", "--rm", "-e", "BRAVE_API_KEY", "mcp/brave-search"],
        env={"BRAVE_API_KEY": "<YOUR_KEY>"},
    ),
    required_config=["Brave Search API Key"],
    dependencies=["Docker"],
    requires_user_input=True,
    user_input_prompt="Enter your Brave Search API Key (get one at https://brave.com/search/api/):",
),
"playwright-mcp": MCPServer(
    description="Browser automation via Playwright (Python/uvx)",
    maintainer="Community",
    mcp_config=MCPConfig(
        command="uvx",
        args=["playwright-mcp"],
    ),
    required_config=[],
    dependencies=["Python", "uv/uvx"],
),
```

**Files Changed:**
- `mcp_manager/server_registry.py` - Add servers
- `README.md` - Update available servers table
- `tests/test_server_registry.py` - Add tests

**Benefits:**
- Users can install brave-search, playwright-mcp immediately
- Shows pattern for community contributions
- Low risk, high value

---

### PR #2: Add Validate Command
**Priority:** HIGH
**Complexity:** MEDIUM
**Impact:** HELP USERS AVOID NPX ISSUES

**What:**
Add `mcp-manager validate` command to check configs:

```bash
mcp-manager validate [--client=claude-code]

# Output:
Validating claude-code configuration...
  ✓ Config file exists: ~/.claude.json
  ✓ Valid JSON syntax
  ⚠ Warning: 'brave-search' uses deprecated 'npx' command (consider Docker alternative)
  ✓ github: Docker (recommended)
  ✓ playwright: uvx (recommended)

Summary: 4 servers, 1 warning, 0 errors
```

**Features:**
- Check config file exists and is valid JSON
- Detect npx usage and warn
- Suggest Docker/uvx alternatives
- Validate required env vars are set
- Check dependencies are installed

**Files Changed:**
- `mcp_manager/cli.py` - Add validate command
- `mcp_manager/validator.py` - NEW: Validation logic
- `tests/test_validator.py` - NEW: Tests
- `README.md` - Document command

**Benefits:**
- Helps users avoid npx timeout/spawn issues
- Catches config errors before Claude Code fails
- Educational (shows best practices)

---

### PR #3: Project-Specific Config Support
**Priority:** MEDIUM
**Complexity:** HIGH
**Impact:** TEAM COLLABORATION

**What:**
Support `.mcp.json` in project directories:

```bash
# In project directory
mcp-manager init [--template=python|web|minimal]

# Creates .mcp.json with appropriate servers
# Shows merged view of global + project configs

mcp-manager list --show-source
# Output:
Installed MCP Servers:
  github (global) - GitHub operations
  brave-search (global) - Web search
  playwright (project) - Browser automation
  memcord (project) - Memory management
```

**Features:**
- `init` command with templates
- Auto-detect project type (package.json, pyproject.toml, etc.)
- Show source of each server (global vs project)
- Merge logic (project overrides global)

**Files Changed:**
- `mcp_manager/cli.py` - Add init command, update list
- `mcp_manager/project_config.py` - NEW: Project config logic
- `mcp_manager/templates/` - NEW: Template files
- `mcp_manager/server_registry.py` - Update get_installed_servers
- `tests/test_project_config.py` - NEW: Tests
- `README.md` - Document feature

**Benefits:**
- Teams can commit `.mcp.json` to repos
- Different projects get different servers
- Reduces global config clutter

---

### PR #4: Extended Registry Support
**Priority:** LOW
**Complexity:** MEDIUM
**Impact:** DISCOVERABILITY

**What:**
Allow adding custom registries beyond built-in:

```bash
# Add custom registry
mcp-manager registry add https://my-registry.com/mcp-servers.json

# Search across all registries
mcp-manager search nuxt
# Shows: nuxt-mcp (custom registry: my-registry.com)
```

**Features:**
- Support external registry URLs
- Merge with built-in registry
- Show source in search results
- Cache registry data

**Benefits:**
- Community can maintain registries
- Enterprise can have private registries
- Faster adoption of new servers

---

## Implementation Strategy

### Phase 1: Quick Wins (This Week)
1. ✅ Fork repo
2. ⏳ Setup dev environment
3. 🎯 PR #1: Add brave-search + playwright-mcp
4. 🎯 PR #2: Add validate command

**Goal:** Get 2 PRs merged, establish credibility

### Phase 2: Major Features (Next Week)
5. 🎯 PR #3: Project config support

**Goal:** Deliver high-value team collaboration feature

### Phase 3: Stretch Goals (Future)
6. 🎯 PR #4: Extended registries (if upstream wants it)

## Code Quality Commitments

- ✅ All PRs include tests (maintain >80% coverage)
- ✅ Follow existing code style (ruff format + check)
- ✅ Update docs (README, docstrings)
- ✅ Pass pre-commit hooks
- ✅ Keep PRs small and focused (one feature per PR)

## Communication Plan

1. **Before starting PR #1:**
   - Open issue describing feature
   - Get maintainer feedback
   - Adjust plan if needed

2. **For each PR:**
   - Reference issue in PR description
   - Include screenshots/examples
   - Explain rationale and use cases
   - Offer to adjust based on feedback

3. **After PRs:**
   - Help with any issues reported
   - Maintain features contributed
   - Continue community engagement

## Success Metrics

- ✅ At least 2 PRs merged
- ✅ Positive maintainer feedback
- ✅ Features used in production (Aegir Systems projects)
- ✅ Community adoption (GitHub stars, PyPI downloads)

## Notes

- Maintainer: nstebbins (check GitHub for contact/preferences)
- License: GPL-3.0 (all contributions must be GPL-compatible)
- Python 3.9+ required (maintain compatibility)
- Keep backward compatibility (don't break existing users)

---

**Let's ship it!** 🚀
