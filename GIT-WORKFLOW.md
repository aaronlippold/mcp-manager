# Git Workflow for MCP Manager Contributions

## Branch Strategy

### Main Branches
- `main` - Synced with upstream/main (clean, deployable)
- Feature branches - One per PR

### Feature Branches

| Branch Name | PR | Purpose |
|-------------|-----|---------|
| `feature/add-community-servers` | #1 | Add brave-search, playwright-mcp (uvx), etc. |
| `feature/validate-command` | #2 | Add `validate` command for npx detection |
| `feature/project-config-support` | #3 | Support `.mcp.json` in project directories |
| `feature/extended-registry` | #4 | Support custom/external registries |

## Workflow

### Initial Setup (Done)
```bash
git remote -v
# origin: aaronlippold/mcp-manager (your fork)
# upstream: nstebbins/mcp-manager (original)
```

### Keep Main Synced
```bash
git checkout main
git fetch upstream
git merge upstream/main
git push origin main
```

### Create Feature Branch
```bash
git checkout main
git pull upstream main  # Ensure up to date
git checkout -b feature/add-community-servers
# Work on this feature...
git push origin feature/add-community-servers
# Create PR to upstream
```

### Working on Multiple Features
```bash
# Start PR #1
git checkout -b feature/add-community-servers
# ... work, commit, push, create PR

# While PR #1 is under review, start PR #2
git checkout main
git checkout -b feature/validate-command
# ... work on separate feature
```

### After PR Merged Upstream
```bash
# Update your fork's main
git checkout main
git fetch upstream
git merge upstream/main
git push origin main

# Delete merged branch
git branch -d feature/add-community-servers
git push origin --delete feature/add-community-servers
```

## Commit Message Format

Follow conventional commits:

```
feat: add brave-search server to registry

- Adds Brave Search MCP server with Docker runtime
- Includes API key configuration
- Updates README with new server

Authored by: Aaron Lippold <lippold@gmail.com>
```

Prefixes:
- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation
- `test:` - Tests
- `refactor:` - Code refactoring
- `chore:` - Maintenance

## PR Workflow

### Before Creating PR
```bash
# Ensure branch is up to date with upstream
git checkout feature/add-community-servers
git fetch upstream
git rebase upstream/main

# Run all checks
poetry run pytest
poetry run ruff format .
poetry run ruff check .
pre-commit run --all-files

# Push to your fork
git push origin feature/add-community-servers
```

### Create PR
```bash
gh pr create --base main --head aaronlippold:feature/add-community-servers \
  --repo nstebbins/mcp-manager \
  --title "feat: add brave-search and playwright-mcp servers" \
  --body "Adds commonly requested community servers..."
```

### Address Review Feedback
```bash
# Make changes
git add .
git commit -m "Address review feedback: ..."
git push origin feature/add-community-servers
# PR automatically updates
```

## Quick Reference

```bash
# Start new feature
git checkout main && git pull upstream main
git checkout -b feature/my-feature

# Daily dev work
poetry shell
pytest
ruff format .
exit

# Ready for PR
pre-commit run --all-files
git push origin feature/my-feature
gh pr create --repo nstebbins/mcp-manager

# Sync main
git checkout main
git fetch upstream && git merge upstream/main
git push origin main
```

## Current Plan

### Phase 1 (This Week)
- [ ] PR #1: Add community servers (brave-search, playwright-mcp)
- [ ] PR #2: Add validate command

### Phase 2 (Next Week)
- [ ] PR #3: Project config support

### Phase 3 (Future)
- [ ] PR #4: Extended registry

One feature branch at a time, clean PRs, easy reviews! 🚀
