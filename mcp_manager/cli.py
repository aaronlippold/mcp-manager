import copy
import json
import os
from enum import Enum
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from . import __version__
from .dependency_checker import check_dependencies
from .health_checker import HealthChecker
from .project_config import detect_project_type, get_template_for_project_type
from .project_scanner import ProjectScanner
from .registry_manager import RegistryManager
from .server_registry import (
    get_config_path,
    get_installed_servers,
    get_mcp_config,
    get_server_info,
    get_ssl_env_vars,
    search_servers,
)
from .setup_helper import ORGANIZATION_PATTERNS, SetupHelper
from .update_checker import check_for_updates, get_update_message
from .user_config import UserConfig
from .validator import ConfigValidator

app = typer.Typer()
config_app = typer.Typer()
registry_app = typer.Typer()
user_config_app = typer.Typer()
app.add_typer(config_app, name="config", help="Manage client configuration")
app.add_typer(registry_app, name="registry", help="Manage MCP server registries")
app.add_typer(user_config_app, name="user-config", help="Manage user preferences and defaults")

console = Console()


@app.callback()
def main_callback():
    """Check for updates before running commands."""
    user_config = UserConfig()

    if user_config.config.get("check_for_updates", True):
        update_available, latest = check_for_updates()

        if update_available and latest:
            console.print(f"\n[yellow]{get_update_message(latest)}[/yellow]\n")


# Version command instead of callback (typer 0.14 compatibility)
@app.command(name="version")
def show_version():
    """Show mcp-manager version."""
    console.print(f"mcp-manager version {__version__}")


# Supported MCP clients
SUPPORTED_CLIENTS = [
    "claude-desktop",
    "claude-code",
    "cursor",
    "codex",
    "cline",
    "continue",
    "vscode",
]


# Kept for backward compatibility but not used in type hints (typer 0.14 incompatibility)
class ClientType(str, Enum):
    CURSOR = "cursor"
    CLAUDE_DESKTOP = "claude-desktop"
    CLAUDE_CODE = "claude-code"
    CODEX = "codex"
    CLINE = "cline"
    CONTINUE = "continue"
    VSCODE = "vscode"


@app.command()
def search(
    keyword: str,
    source: str = typer.Option(
        "builtin", "--source", "-s", help="Search source: builtin, official, or all"
    ),
):
    """
    Search for MCP servers matching the keyword.

    Sources:
    - builtin: Built-in curated servers (15 servers)
    - official: Official MCP registry (100+ servers)
    - all: Search both builtin and official
    """
    all_matches = []

    # Search builtin registry
    if source in ["builtin", "all"]:
        builtin_matches = search_servers(keyword)
        for server_name in builtin_matches:
            info = get_server_info(server_name)
            all_matches.append(
                {
                    "name": server_name,
                    "description": info.description,
                    "maintainer": info.maintainer,
                    "source": "builtin",
                }
            )

    # Search official registry
    if source in ["official", "all"]:
        from .official_registry import search_official_registry

        official_matches = search_official_registry(keyword, limit=20)
        for server_name, server_info in official_matches:
            all_matches.append(
                {
                    "name": server_name,
                    "description": server_info.description[:80],  # Truncate long descriptions
                    "maintainer": server_info.maintainer,
                    "source": "official",
                }
            )

    if not all_matches:
        console.print(f"[red]No servers found matching:[/red] {keyword}")
        console.print(f"[dim]Searched: {source}[/dim]")
        return

    table = Table(
        title=f"Found {len(all_matches)} matching server(s) in {source}",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Server", style="cyan")
    table.add_column("Description")
    table.add_column("Maintainer", style="green")

    if source == "all":
        table.add_column("Source", style="dim")

    for match in all_matches:
        if source == "all":
            table.add_row(match["name"], match["description"], match["maintainer"], match["source"])
        else:
            table.add_row(match["name"], match["description"], match["maintainer"])

    console.print(table)


@app.command()
def info(server_name: str):
    """
    Display detailed information about a specific server.
    """
    server_info = get_server_info(server_name)
    if not server_info:
        console.print(f"[red]Server not found:[/red] {server_name}")
        return

    panel_content = [
        f"[bold cyan]Server:[/bold cyan] {server_name}",
        f"[bold]Description:[/bold] {server_info.description}",
        f"[bold green]Maintainer:[/bold green] {server_info.maintainer}",
    ]

    if server_info.dependencies:
        panel_content.append(
            f"[bold yellow]Dependencies:[/bold yellow] {', '.join(server_info.dependencies)}"
        )

    panel = Panel.fit(
        "\n".join(panel_content),
        title="Server Information",
        border_style="blue",
    )
    console.print(panel)

    if server_info.required_config:
        config_table = Table(title="Required Configuration", show_header=False, box=None)
        for config in server_info.required_config:
            config_table.add_row("•", config)
        console.print(config_table)


@app.command()
def install(
    server: List[str] = typer.Option(  # noqa: B008
        ...,
        "--server",
        help="Server(s) to install (can specify multiple: --server github --server brave-search)",
    ),
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Install one or more servers for the specified client.

    Examples:
      mcp-manager install --server github
      mcp-manager install --server github --server brave-search --client claude-code
    """
    for server_name in server:
        console.print(f"\n[bold]Installing {server_name}...[/bold]")
        _install_single_server(server_name, client)


def _install_single_server(server_name: str, client: str):
    """Install a single server (internal helper)."""
    server_info = get_server_info(server_name)
    if not server_info:
        console.print(f"[red]Server not found:[/red] {server_name}")
        return

    dependencies = server_info.dependencies
    if dependencies:
        all_installed, missing_deps = check_dependencies(dependencies)
        if not all_installed:
            console.print("[red]Missing required dependencies:[/red]")
            for dep in missing_deps:
                console.print(f"• {dep}")
            console.print("\n[yellow]Please install the missing dependencies and try again.[/yellow]")
            return

    mcp_config = get_mcp_config(server_name)
    if not mcp_config:
        console.print(f"[red]No MCP configuration available for server:[/red] {server_name}")
        return

    if server_info.requires_user_input and server_info.user_input_prompt:
        user_input = typer.prompt(server_info.user_input_prompt)
        mcp_config = copy.deepcopy(mcp_config)
        mcp_config["args"] = [
            arg.replace("{user_directory}", user_input) if isinstance(arg, str) else arg
            for arg in mcp_config["args"]
        ]
        if mcp_config.get("env"):
            mcp_config["env"] = {
                key: value.replace("<YOUR_TOKEN>", user_input) if isinstance(value, str) else value
                for key, value in mcp_config["env"].items()
            }

    # Inject SSL certificate environment variables for corporate proxy support
    ssl_env = get_ssl_env_vars()
    if ssl_env:
        if "env" not in mcp_config:
            mcp_config["env"] = {}
        # Merge SSL env vars (don't overwrite user-provided values)
        for key, value in ssl_env.items():
            if key not in mcp_config["env"]:
                mcp_config["env"][key] = value

        # For Docker containers, add -e flags for SSL env vars
        if mcp_config.get("command") == "docker":
            args = mcp_config.get("args", [])
            # Add -e flags before the image name
            for key in ssl_env.keys():
                if "-e" not in args or key not in args:
                    # Find position to insert (before image name, after other flags)
                    insert_pos = len(args) - 1  # Before last arg (image name)
                    args.insert(insert_pos, "-e")
                    args.insert(insert_pos + 1, key)
            mcp_config["args"] = args

    config_file = get_config_path(client)
    if not config_file.exists():
        if client == "claude-code":
            console.print(f"[red]Claude Code config file not found at:[/red] {config_file}")
            console.print(
                "[yellow]Please ensure Claude Code is installed and configured before installing MCP "
                "servers.[/yellow]"
            )
            return
        console.print(f"[red]Config file not found at:[/red] {config_file}")
        return

    try:
        with open(config_file) as f:
            config = json.load(f)

        if "mcpServers" not in config:
            config["mcpServers"] = {}

        config["mcpServers"][server_name] = mcp_config

        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)

        console.print(f"[green]Successfully installed[/green] {server_name} for {client}")

    except Exception as e:
        console.print(f"[red]Error updating {client} config:[/red] {str(e)}")
        return


@app.command()
def uninstall(
    server_name: str,
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Remove a server from the client configuration.
    """
    config_file = get_config_path(client)

    if not config_file.exists():
        console.print(f"[red]Config file not found at:[/red] {config_file}")
        return

    try:
        with open(config_file) as f:
            config = json.load(f)

        if "mcpServers" not in config or server_name not in config["mcpServers"]:
            console.print(f"[red]Server {server_name} is not installed in {client} config[/red]")
            return

        del config["mcpServers"][server_name]

        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)

        console.print(f"[green]Successfully removed[/green] {server_name} from {client} config")

    except Exception as e:
        console.print(f"[red]Error updating {client} config:[/red] {str(e)}")
        return


@config_app.command("path")
def config_path(
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Show current client config file path.
    """
    config_file = get_config_path(client)
    console.print(f"Current {client} config path: {config_file}")
    console.print(f"Config exists: {config_file.exists()}")


@config_app.command("set-path")
def set_config_path(
    new_path: str,
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Set a new path for the client config file.
    """
    new_path = Path(os.path.expanduser(new_path))

    # Ensure the directory exists
    new_path.parent.mkdir(parents=True, exist_ok=True)

    # If old config exists, copy it to new location
    old_config = get_config_path(client)
    if old_config.exists():
        if new_path.exists():
            overwrite = typer.confirm("Config file already exists at new location. Overwrite?")
            if not overwrite:
                console.print("Operation cancelled")
                return
        with old_config.open() as f:
            config = json.load(f)
        with new_path.open("w") as f:
            json.dump(config, f, indent=2)

    # Store the custom path in user's home directory
    custom_path_file = Path(os.path.expanduser(f"~/.mcp_manager_{client}_config"))
    with custom_path_file.open("w") as f:
        f.write(str(new_path))

    console.print(f"[green]Successfully set new {client} config path to:[/green] {new_path}")


@app.command()
def list(
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
    show_source: bool = typer.Option(
        False, "--show-source", help="Show whether server is from global config or project .mcp.json"
    ),
):
    """
    List all installed MCP servers.
    """
    installed_servers = get_installed_servers(client)

    if not installed_servers:
        console.print(f"[yellow]No MCP servers are currently installed for {client}.[/yellow]")
        return

    # If show-source, check for project config
    project_servers = set()
    if show_source:
        from .project_config import get_project_config

        project_config = get_project_config()
        project_servers = set(project_config.get("mcpServers", {}).keys())

    table = Table(
        title=f"Installed MCP Servers for {client}", show_header=True, header_style="bold magenta"
    )
    table.add_column("Server Name", style="cyan")
    table.add_column("Description")
    table.add_column("Maintainer", style="green")

    if show_source:
        table.add_column("Source", style="dim")

    for server in installed_servers:
        if show_source:
            source = "project" if server["name"] in project_servers else "global"
            table.add_row(server["name"], server["description"], server["maintainer"], source)
        else:
            table.add_row(server["name"], server["description"], server["maintainer"])

    console.print(table)


@app.command()
def validate(
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Validate MCP configuration and detect potential issues.
    """
    console.print(f"[bold]Validating {client} configuration...[/bold]\n")

    validator = ConfigValidator(client)
    result = validator.validate()

    # Display config file info
    config_path = get_config_path(client)
    console.print(f"[bold cyan]Config File:[/bold cyan] {config_path}")
    console.print(f"[bold cyan]Exists:[/bold cyan] {config_path.exists()}\n")

    # Display info messages
    if result.info:
        for info in result.info:
            console.print(f"[blue]ℹ[/blue] {info['message']}")
        console.print()

    # Display warnings
    if result.warnings:
        console.print("[bold yellow]⚠ Warnings:[/bold yellow]")
        for warning in result.warnings:
            server = f" [{warning['server']}]" if warning.get("server") else ""
            console.print(f"  [yellow]•[/yellow]{server} {warning['message']}")
            if warning.get("recommendation"):
                console.print(f"    [dim]→ {warning['recommendation']}[/dim]")
        console.print()

    # Display errors
    if result.errors:
        console.print("[bold red]✗ Errors:[/bold red]")
        for error in result.errors:
            server = f" [{error['server']}]" if error.get("server") else ""
            console.print(f"  [red]•[/red]{server} {error['message']}")
            if error.get("fix"):
                console.print(f"    [dim]→ Fix: {error['fix']}[/dim]")
        console.print()

    # Summary
    summary_panel = Panel(
        f"Servers checked: {result.servers_checked}\n"
        f"Warnings: {len(result.warnings)}\n"
        f"Errors: {len(result.errors)}\n"
        f"Status: [{'green]✓ HEALTHY' if result.is_healthy else 'red]✗ ISSUES FOUND'}[/]",
        title="Validation Summary",
        border_style="green" if result.is_healthy else "red",
    )
    console.print(summary_panel)

    if not result.is_healthy:
        raise typer.Exit(code=1)


@app.command()
def init(
    template: Optional[str] = typer.Option(None, help="Template: python, web, node, minimal"),
    force: bool = typer.Option(False, "--force", "-f", help="Overwrite existing .mcp.json"),
    use_defaults: bool = typer.Option(
        True, "--use-defaults/--no-defaults", help="Use user-configured defaults for project type"
    ),
):
    """
    Initialize project-specific MCP configuration (.mcp.json).
    """
    mcp_file = Path(".mcp.json")

    # Check if file already exists
    if mcp_file.exists() and not force:
        console.print("[yellow]⚠ .mcp.json already exists in this directory[/yellow]")
        console.print("Use --force to overwrite")
        raise typer.Exit(code=1)

    # Detect or use specified template
    if template:
        project_type = template.lower()
        console.print(f"Using template: [cyan]{project_type}[/cyan]")
    else:
        project_type = detect_project_type()
        console.print(f"Detected project type: [cyan]{project_type}[/cyan]")

    # Get config - use user defaults if enabled
    if use_defaults:
        user_config = UserConfig()
        default_servers = user_config.get_project_type_defaults(project_type)

        if default_servers:
            console.print(f"[dim]Using your configured defaults for {project_type}[/dim]")
            config = {"mcpServers": {}}
            for server_name in default_servers:
                server_config = get_mcp_config(server_name)
                if server_config:
                    config["mcpServers"][server_name] = server_config
        else:
            # Fall back to template
            config = get_template_for_project_type(project_type)
    else:
        # Just use template
        config = get_template_for_project_type(project_type)

    # Write .mcp.json
    with open(mcp_file, "w") as f:
        json.dump(config, f, indent=2)

    console.print("[green]✓[/green] Created .mcp.json")

    # Show what was created
    server_count = len(config.get("mcpServers", {}))
    if server_count > 0:
        console.print(f"\n[bold]Project-specific servers ({server_count}):[/bold]")
        for name in config.get("mcpServers", {}).keys():
            server_info = get_server_info(name)
            desc = server_info.description if server_info else "MCP server"
            console.print(f"  • [cyan]{name}[/cyan] - {desc}")
    else:
        console.print("\n[dim]No project-specific servers (will use global servers only)[/dim]")

    # Show next steps
    console.print("\n[bold]Next steps:[/bold]")
    console.print("  1. Edit .mcp.json to customize servers")
    console.print("  2. Restart Claude Code/Desktop to load new config")
    console.print("  3. Optional: git add .mcp.json (to share with team)")


@app.command()
def health(
    server: Optional[str] = typer.Option(None, help="Test specific server (tests all if not specified)"),
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Test MCP server health and connectivity.
    """
    console.print(f"[bold]Testing MCP servers for {client}...[/bold]\n")

    checker = HealthChecker(client)

    if server:
        # Test specific server - need to get its config
        config_path = get_config_path(client)
        if not config_path.exists():
            console.print(f"[red]Config file not found:[/red] {config_path}")
            raise typer.Exit(code=1)

        with open(config_path) as f:
            config = json.load(f)

        server_config = config.get("mcpServers", {}).get(server)
        if not server_config:
            console.print(f"[red]Server '{server}' not found in configuration[/red]")
            raise typer.Exit(code=1)

        result = checker.test_server(server, server_config)
        results = [result]
    else:
        # Test all servers
        results = checker.test_all_servers()

    if not results:
        console.print("[yellow]No servers configured to test[/yellow]")
        return

    # Display results
    for result in results:
        status_color = "green" if result["status"] == "healthy" else "red"
        console.print(f"[bold {status_color}]{result['name']}[/bold {status_color}]")

        for check_name, passed, message in result["checks"]:
            symbol = "✓" if passed else "✗"
            color = "green" if passed else "red"
            console.print(f"  [{color}]{symbol}[/{color}] {check_name}: {message}")

        if result["startup_time"]:
            console.print(f"  [cyan]⏱[/cyan] Startup time: {result['startup_time']}ms")

        console.print()

    # Summary
    healthy = sum(1 for r in results if r["status"] == "healthy")
    errors = sum(1 for r in results if r["status"] == "error")

    summary = Panel(
        f"Total: {len(results)} server(s)\nHealthy: {healthy}\nErrors: {errors}",
        title="Health Check Summary",
        border_style="green" if errors == 0 else "red",
    )
    console.print(summary)

    if errors > 0:
        raise typer.Exit(code=1)


@registry_app.command("list")
def registry_list():
    """List all configured MCP registries."""
    manager = RegistryManager()

    table = Table(title="Configured MCP Registries", show_header=True, header_style="bold magenta")
    table.add_column("Registry", style="cyan")
    table.add_column("Type")
    table.add_column("Description")
    table.add_column("Status", style="green")

    for name, config in manager.registries.items():
        status = "✓ Enabled" if config.get("enabled", True) else "✗ Disabled"
        table.add_row(name, config.get("type", "unknown"), config.get("description", ""), status)

    console.print(table)


@registry_app.command("add")
def registry_add(
    name: str,
    url: str,
    auth_key: Optional[str] = typer.Option(None, help="API authentication key"),
    description: Optional[str] = typer.Option(None, help="Registry description"),
):
    """Add a custom MCP registry."""
    manager = RegistryManager()
    manager.add_registry(name, url, auth_key, description or f"Custom registry: {url}")

    console.print(f"[green]✓[/green] Added registry: [cyan]{name}[/cyan]")
    console.print(f"  URL: {url}")
    if auth_key:
        console.print("  Auth: Configured")


@registry_app.command("remove")
def registry_remove(name: str):
    """Remove a custom registry."""
    manager = RegistryManager()

    if manager.remove_registry(name):
        console.print(f"[green]✓[/green] Removed registry: [cyan]{name}[/cyan]")
    else:
        if name in ["builtin", "official"]:
            console.print(f"[red]Cannot remove default registry:[/red] {name}")
        else:
            console.print(f"[yellow]Registry not found:[/yellow] {name}")
        raise typer.Exit(code=1)


@app.command()
def setup(
    project_dir: Optional[str] = typer.Option(
        None, "--project-dir", help="Project directory to analyze (default: current directory)"
    ),
    client: str = typer.Option(
        "claude-desktop", "--client", help="Client type (cursor, claude-desktop, or claude-code)"
    ),
):
    """
    Analyze your MCP setup and optionally migrate to recommended pattern.

    Interactive wizard that:
    1. Analyzes your current organization
    2. Shows how close you are to recommended patterns
    3. Lets you preview changes
    4. Optionally migrates to your chosen pattern
    """
    # Change to project directory if specified
    original_dir = Path.cwd()
    if project_dir:
        project_path = Path(project_dir).expanduser().resolve()
        if not project_path.exists():
            console.print(f"[red]Directory not found:[/red] {project_dir}")
            return
        import os

        os.chdir(project_path)
        console.print(f"[dim]Analyzing project: {project_path}[/dim]\n")

    try:
        helper = SetupHelper(client)

        console.print("[bold]MCP Configuration Setup Wizard[/bold]\n")

        # Step 1: Analyze current setup
        console.print("[bold cyan]Step 1:[/bold cyan] Analyzing your current setup...\n")
        analysis = helper.analyze_current_config()

        if not analysis["config_exists"]:
            console.print(f"[yellow]No configuration file found for {client}[/yellow]")
            console.print(f"Location: {helper.config_path}\n")
            console.print("Run mcp-manager install <server> to set up your first server.")
            return

        # Show current state
        console.print("[bold]Current Configuration:[/bold]")
        console.print(f"  Total servers: {analysis['total_servers']}")
        console.print(f"  Docker: {len(analysis['servers_by_runtime']['docker'])}")
        console.print(f"  uvx: {len(analysis['servers_by_runtime']['uvx'])}")
        console.print(f"  npx: {len(analysis['servers_by_runtime']['npx'])}")
        console.print(f"  Project .mcp.json: {'Yes' if analysis['has_project_config'] else 'No'}")
        console.print(f"  Detected pattern: {analysis['detected_pattern']}\n")

        # Step 2: Show pattern match scores
        console.print("[bold cyan]Step 2:[/bold cyan] How your setup compares to patterns:\n")

        pattern_scores = []
        for pattern_name, pattern_info in ORGANIZATION_PATTERNS.items():
            match = helper.calculate_pattern_match(pattern_name)
            pattern_scores.append((pattern_name, match))

            console.print(f"[bold]{pattern_info['name']}[/bold] - Match: {match['match_score']}%")
            console.print(f"  {pattern_info['description']}")

            if match["differences"]:
                console.print("  [dim]Differences:[/dim]")
                for diff in match["differences"][:3]:  # Show top 3
                    console.print(f"    • {diff}")
            console.print()

        # Step 3: Ask if they want to see migration preview
        best_match = max(pattern_scores, key=lambda x: x[1]["match_score"])
        current_match = best_match[1]["match_score"]

        if current_match >= 80:
            pattern_name = best_match[0]
            console.print(
                f"[green]✓ Your setup is {current_match}% aligned with '{pattern_name}' pattern![/green]"
            )
            console.print("No migration needed.\n")
            helper.save_preference(pattern_name)
            return

        console.print("[bold cyan]Step 3:[/bold cyan] Would you like to see migration options?\n")

        show_migration = typer.confirm("Show migration preview?", default=True)

        if not show_migration:
            console.print("\nNo changes made. Run 'mcp-manager setup' again anytime.")
            return

        # Step 4: Show migration preview
        console.print("\n[bold cyan]Step 4:[/bold cyan] Migration Preview\n")

        for pattern_name in ["recommended", "global_only", "project_only"]:
            preview = helper.get_migration_preview(pattern_name)

            if preview["changes"]:
                pattern_info = ORGANIZATION_PATTERNS[pattern_name]
                console.print(f"[bold]{pattern_info['name']}:[/bold]")
                for change in preview["changes"]:
                    console.print(f"  • {change}")
                console.print()

        # Step 5: Let user choose
        console.print("[bold cyan]Step 5:[/bold cyan] Choose your preferred pattern\n")

        console.print("Available patterns:")
        console.print("  1. recommended - Minimal global + project-specific (best for teams)")
        console.print("  2. global-only - All servers global (simple)")
        console.print("  3. project-only - Everything in .mcp.json (maximum control)")
        console.print("  4. keep-current - No changes\n")

        choice = typer.prompt("Enter choice (1-4)", type=int, default=4)

        pattern_map = {1: "recommended", 2: "global_only", 3: "project_only", 4: None}
        chosen_pattern = pattern_map.get(choice)

        if chosen_pattern is None:
            console.print("\n[dim]No changes made.[/dim]")
            return

        # Save preference
        helper.save_preference(chosen_pattern)
        console.print(f"\n[green]✓[/green] Saved preference: {chosen_pattern}")
        console.print("\n[bold]Next steps:[/bold]")
        console.print(f"  1. Use 'mcp-manager migrate --pattern {chosen_pattern}' to apply changes")
        console.print("  2. Or use 'mcp-manager init' in projects to create .mcp.json")
        console.print("  3. Run 'mcp-manager validate' to check your config anytime")

    finally:
        # Restore original directory
        if project_dir:
            import os

            os.chdir(original_dir)


@user_config_app.command("show")
def user_config_show():
    """Show current user configuration."""
    config = UserConfig()

    console.print("[bold]User Configuration[/bold]\n")
    console.print(f"[bold cyan]Config file:[/bold cyan] {config.config_file}")
    console.print(f"[bold cyan]Default client:[/bold cyan] {config.get_default_client()}")
    console.print(f"[bold cyan]Preferred pattern:[/bold cyan] {config.get_preferred_pattern()}\n")

    # Project locations
    locations = config.get_project_locations()
    if locations:
        console.print("[bold]Project Locations:[/bold]")
        for loc in locations:
            console.print(f"  • {loc}")
        console.print()

    # Project type defaults
    console.print("[bold]Project Type Defaults:[/bold]")
    for ptype, servers in config.config.get("project_type_defaults", {}).items():
        if servers:
            console.print(f"  [cyan]{ptype}:[/cyan] {', '.join(servers)}")


@user_config_app.command("add-location")
def user_config_add_location(path: str):
    """Add a project location to scan for MCP configs."""
    config = UserConfig()
    config.add_project_location(path)

    expanded = Path(path).expanduser().resolve()
    console.print(f"[green]✓[/green] Added project location: {expanded}")


@user_config_app.command("remove-location")
def user_config_remove_location(path: str):
    """Remove a project location."""
    config = UserConfig()

    if config.remove_project_location(path):
        console.print(f"[green]✓[/green] Removed project location: {path}")
    else:
        console.print(f"[yellow]Location not found:[/yellow] {path}")
        raise typer.Exit(code=1)


@user_config_app.command("set-defaults")
def user_config_set_defaults(
    project_type: str,
    servers: str,
):
    """
    Set default MCP servers for a project type.

    Args:
        project_type: Project type (python, nuxt, vue, etc.)
        servers: Comma-separated server names (e.g., "github,brave-search,playwright-mcp")
    """
    config = UserConfig()
    server_list = [s.strip() for s in servers.split(",")]
    config.set_project_type_defaults(project_type, server_list)

    console.print(f"[green]✓[/green] Set defaults for [cyan]{project_type}[/cyan]:")
    for server in server_list:
        console.print(f"  • {server}")


@user_config_app.command("get-defaults")
def user_config_get_defaults(project_type: str):
    """Get default MCP servers for a project type."""
    config = UserConfig()
    servers = config.get_project_type_defaults(project_type)

    if servers:
        console.print(f"[bold]Defaults for {project_type}:[/bold]")
        for server in servers:
            console.print(f"  • {server}")
    else:
        console.print(f"[yellow]No defaults configured for:[/yellow] {project_type}")


@app.command()
def scan(
    directory: Optional[str] = typer.Option(
        None, "--directory", "-d", help="Directory to scan (uses configured locations if not specified)"
    ),
    recursive: bool = typer.Option(True, "--recursive/--no-recursive", help="Scan subdirectories"),
):
    """
    Scan for projects and analyze their MCP configurations.
    """
    scanner = ProjectScanner()

    if directory:
        scan_path = Path(directory).expanduser().resolve()
        if not scan_path.exists():
            console.print(f"[red]Directory not found:[/red] {directory}")
            raise typer.Exit(code=1)

        console.print(f"[bold]Scanning {scan_path}...[/bold]\n")
        projects = scanner.scan_directory(scan_path, recursive=recursive)
    else:
        locations = scanner.user_config.get_project_locations()
        if not locations:
            console.print("[yellow]No project locations configured.[/yellow]")
            console.print("Add locations with: mcp-manager user-config add-location <path>")
            raise typer.Exit(code=1)

        console.print(f"[bold]Scanning {len(locations)} configured location(s)...[/bold]\n")
        projects = scanner.scan_all_locations(recursive=recursive)

    # Analyze
    analysis = scanner.analyze_projects(projects)

    # Display results
    console.print(f"[bold]Found {analysis['total_projects']} project(s)[/bold]\n")

    # By type
    console.print("[bold]Projects by type:[/bold]")
    for ptype, plist in analysis["by_type"].items():
        console.print(f"  [cyan]{ptype}:[/cyan] {len(plist)} project(s)")

    console.print("\n[bold]MCP Configuration:[/bold]")
    console.print(f"  With .mcp.json: {analysis['with_mcp_config']}")
    console.print(f"  Without .mcp.json: {analysis['without_mcp_config']}")

    # Show projects missing recommended servers
    if analysis["missing_recommended_servers"]:
        console.print("\n[bold yellow]Projects that could use MCP setup:[/bold yellow]")
        for item in analysis["missing_recommended_servers"][:10]:  # Show first 10
            console.print(f"  • {item['project']} ({item['type']})")

        if len(analysis["missing_recommended_servers"]) > 10:
            remaining = len(analysis["missing_recommended_servers"]) - 10
            console.print(f"  [dim]... and {remaining} more[/dim]")

        console.print("\nRun 'mcp-manager apply-defaults' to set up these projects.")


@app.command()
def apply_defaults(
    project_type: Optional[str] = typer.Option(
        None, "--project-type", help="Apply to specific project type only"
    ),
    dry_run: bool = typer.Option(
        True, "--dry-run/--execute", help="Show what would happen (default: dry-run)"
    ),
):
    """
    Apply default MCP configurations to projects.

    By default runs in dry-run mode. Use --execute to actually create .mcp.json files.
    """
    scanner = ProjectScanner()
    projects_to_setup = scanner.get_projects_needing_setup(project_type=project_type)

    if not projects_to_setup:
        console.print("[green]✓ All projects already have MCP configuration![/green]")
        return

    console.print(f"[bold]Found {len(projects_to_setup)} project(s) to configure:[/bold]\n")

    # Group by type
    by_type = {}
    for project in projects_to_setup:
        if project.project_type not in by_type:
            by_type[project.project_type] = []
        by_type[project.project_type].append(project)

    # Show what will be done
    for ptype, plist in by_type.items():
        defaults = scanner.user_config.get_project_type_defaults(ptype)
        console.print(f"[bold cyan]{ptype}[/bold cyan] ({len(plist)} project(s)):")
        console.print(f"  Default servers: {', '.join(defaults)}")
        console.print("  Projects:")
        for proj in plist[:5]:
            console.print(f"    • {proj.path}")
        if len(plist) > 5:
            console.print(f"    [dim]... and {len(plist) - 5} more[/dim]")
        console.print()

    if dry_run:
        console.print("[yellow]DRY RUN - No changes made[/yellow]")
        console.print("Use --execute to actually create .mcp.json files")
        return

    # Execute - create .mcp.json files
    console.print("[bold]Creating .mcp.json files...[/bold]\n")

    success_count = 0
    for project in projects_to_setup:
        try:
            defaults = scanner.user_config.get_project_type_defaults(project.project_type)
            config = {"mcpServers": {}}

            # Add each default server
            for server_name in defaults:
                server_config = get_mcp_config(server_name)
                if server_config:
                    config["mcpServers"][server_name] = server_config

            # Write .mcp.json
            mcp_file = project.path / ".mcp.json"
            with open(mcp_file, "w") as f:
                json.dump(config, f, indent=2)

            console.print(f"[green]✓[/green] {project.path}")
            success_count += 1

        except Exception as e:
            console.print(f"[red]✗[/red] {project.path}: {str(e)}")

    console.print(f"\n[bold]Created {success_count}/{len(projects_to_setup)} .mcp.json files[/bold]")


def main():
    app()
