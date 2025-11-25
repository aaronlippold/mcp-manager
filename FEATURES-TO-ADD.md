# All Features to Add - Single Branch

**Branch:** `feature/comprehensive-enhancements`
**Goal:** Add all missing functionality in one comprehensive update

---

## Features Summary

1. ✅ **Add Missing Community Servers** - Expand registry with popular servers
2. ✅ **Add Validate Command** - Detect npx, check config health
3. ✅ **Project Config Support** - Support `.mcp.json` in project roots
4. ✅ **Add uvx Runtime Support** - Support Python/uvx servers
5. ⚠️ **Extended Registry** - Maybe skip (complex, can add later)

---

## Feature #1: Expand Server Registry

**Add these commonly-used servers:**

```python
# In server_registry.py MCP_SERVERS dict:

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
    user_input_prompt="Enter your Brave Search API Key:",
),

"playwright-mcp": MCPServer(
    description="Browser automation via Playwright (Python/uvx version)",
    maintainer="Community",
    mcp_config=MCPConfig(
        command="uvx",
        args=["playwright-mcp"],
    ),
    required_config=[],
    dependencies=["Python", "uv"],
),

"memcord": MCPServer(
    description="Privacy-first memory management for chat history",
    maintainer="Community",
    mcp_config=MCPConfig(
        command="uvx",
        args=["memcord"],
    ),
    required_config=[],
    dependencies=["Python", "uv"],
),
```

**Files to modify:**
- `mcp_manager/server_registry.py` - Add servers
- `README.md` - Update server table
- `mcp_manager/dependency_checker.py` - Add uv/uvx check

---

## Feature #2: Add Validate Command

**New command:** `mcp-manager validate [--client=claude-code]`

**What it checks:**
1. Config file exists and is valid JSON
2. Detects npx usage (warn about deprecated runtime)
3. Suggests Docker/uvx alternatives
4. Validates environment variables are set
5. Checks dependencies are installed
6. Tests server can be reached (optional --test-connection)

**Example output:**
```bash
$ mcp-manager validate --client claude-code

Validating claude-code configuration...

Config File:
  ✓ File exists: /Users/alippold/.claude.json
  ✓ Valid JSON syntax
  ✓ Has mcpServers section

Servers (4 total):
  ✓ github: docker (recommended)
  ✓ brave-search: docker (recommended)
  ⚠ puppeteer: npx (deprecated - consider 'playwright-mcp' with uvx)
  ✗ memcord: uv (ERROR: uv not found in PATH)

Dependencies:
  ✓ Docker installed and running
  ✗ uv/uvx not installed

Recommendations:
  1. Replace 'puppeteer' (npx) with 'playwright-mcp' (uvx)
  2. Install uv: curl -LsSf https://astral.sh/uv/install.sh | sh

Summary: 2 warnings, 1 error
```

**Files to create:**
- `mcp_manager/validator.py` - New validation logic
- `mcp_manager/cli.py` - Add validate command
- `mcp_manager/tests/test_validator.py` - Tests

---

## Feature #3: Project-Specific Config Support

**New commands:**
- `mcp-manager init [--template=python|web|minimal]` - Create `.mcp.json`
- `mcp-manager list --show-source` - Show where each server is from

**How it works:**

1. Detect `.mcp.json` in current directory
2. Merge with global config (project overrides global)
3. Show combined view

**Example:**
```bash
$ cd ~/projects/my-nuxt-app

$ mcp-manager init --template=web
Created .mcp.json with web development servers
  - playwright

$ mcp-manager list --show-source
MCP Servers:
  github (global) - GitHub operations
  brave-search (global) - Web search
  playwright (project) - Browser automation

$ cat .mcp.json
{
  "mcpServers": {
    "playwright": {
      "command": "uvx",
      "args": ["playwright-mcp"]
    }
  }
}
```

**Templates to create:**
- `minimal.json` - Empty (uses global only)
- `python.json` - playwright-mcp (uvx)
- `web.json` - playwright-mcp (uvx)
- `ruby.json` - (future: ruby-lsp-mcp)

**Files to create/modify:**
- `mcp_manager/project_config.py` - New module for project detection
- `mcp_manager/templates/*.json` - Template files
- `mcp_manager/cli.py` - Add init command, update list with --show-source
- `mcp_manager/server_registry.py` - Add merge logic for project configs
- `mcp_manager/tests/test_project_config.py` - Tests

---

## Feature #4: Add uvx/uv Runtime Support

**What:**
Add support for Python-based servers using uvx:

**Update dependency checker:**
```python
def check_uv() -> Tuple[bool, List[str]]:
    """Check if uv/uvx is installed."""
    missing = []
    if not shutil.which("uvx"):
        missing.append("uv (install: curl -LsSf https://astral.sh/uv/install.sh | sh)")
    return len(missing) == 0, missing
```

**Files to modify:**
- `mcp_manager/dependency_checker.py` - Add check_uv()
- Update check_dependencies() to handle "Python", "uv" dependencies

---

## Feature #5: Extended Registry (SKIP FOR NOW)

**Rationale:**
- Most complex feature
- Can add in future PR after establishing credibility
- Current hardcoded registry works fine for initial improvements

**If added later:**
- Support external registry URLs
- Cache registry data
- Merge multiple registries
- Show source in search results

---

## Implementation Order

### Phase 1: Core Improvements (One branch)
1. ✅ Add uvx/uv dependency checker
2. ✅ Add community servers (brave-search, playwright-mcp, memcord)
3. ✅ Add validate command
4. ✅ Add project config support (init + list --show-source)

### Phase 2: Polish
5. ✅ Write comprehensive tests
6. ✅ Update documentation (README, docs/)
7. ✅ Run all quality checks

### Phase 3: Submit
8. ✅ Create single comprehensive PR to upstream
9. ✅ Respond to feedback
10. ✅ Iterate until merged

---

## Files That Will Be Modified/Created

### Modified
- `mcp_manager/server_registry.py` - Add 3+ servers
- `mcp_manager/dependency_checker.py` - Add uvx check
- `mcp_manager/cli.py` - Add validate, init commands, update list
- `README.md` - Update server list, document new commands
- `pyproject.toml` - Bump version to 0.3.0

### Created
- `mcp_manager/validator.py` - Validation logic
- `mcp_manager/project_config.py` - Project detection/merging
- `mcp_manager/templates/minimal.json` - Empty template
- `mcp_manager/templates/python.json` - Python project template
- `mcp_manager/templates/web.json` - Web project template
- `mcp_manager/tests/test_validator.py` - Validator tests
- `mcp_manager/tests/test_project_config.py` - Project config tests

**Estimated changes:**
- ~500-800 lines of new code
- ~300-400 lines of tests
- ~100 lines of docs

**All in ONE feature branch, ONE comprehensive PR!**

---

## Success Criteria

✅ All existing tests pass
✅ New tests cover new features (>80% coverage)
✅ Pre-commit hooks pass
✅ Ruff formatting and linting clean
✅ Documentation updated
✅ Works for all 3 clients (claude-desktop, claude-code, cursor)
✅ Backward compatible (doesn't break existing users)

Ready to build! 🚀
