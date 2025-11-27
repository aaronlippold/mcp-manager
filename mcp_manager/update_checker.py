"""Check for package updates from PyPI."""

import json
import time
from pathlib import Path
from typing import Optional, Tuple

from platformdirs import user_cache_dir

from . import __version__

try:
    import requests

    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False


def get_latest_version() -> Optional[str]:
    """
    Get latest version from PyPI.

    Returns:
        Latest version string or None if unavailable
    """
    if not REQUESTS_AVAILABLE:
        return None

    try:
        # Use corporate SSL support from official_registry
        from .official_registry import get_ca_bundle

        ca_bundle = get_ca_bundle()
        verify = ca_bundle if ca_bundle else True

        response = requests.get(
            "https://pypi.org/pypi/mcp-manager/json",
            timeout=5,
            verify=verify
        )
        response.raise_for_status()
        data = response.json()
        return data["info"]["version"]
    except Exception:
        return None


def compare_versions(current: str, latest: str) -> bool:
    """
    Compare version strings.

    Args:
        current: Current version
        latest: Latest version

    Returns:
        True if latest > current
    """
    try:
        from packaging import version

        return version.parse(latest) > version.parse(current)
    except Exception:
        # Fallback to string comparison if packaging not available
        return latest > current


def should_check_for_updates(check_interval_hours: int = 24) -> bool:
    """
    Check if it's time to check for updates.

    Args:
        check_interval_hours: Hours between checks

    Returns:
        True if should check
    """
    cache_dir = Path(user_cache_dir("mcp-manager", appauthor=False))
    cache_dir.mkdir(parents=True, exist_ok=True)
    timestamp_file = cache_dir / "last_update_check"

    if not timestamp_file.exists():
        return True

    try:
        with open(timestamp_file) as f:
            last_check = float(f.read().strip())

        hours_since = (time.time() - last_check) / 3600
        return hours_since >= check_interval_hours
    except Exception:
        return True


def record_update_check():
    """Record that we checked for updates."""
    cache_dir = Path(user_cache_dir("mcp-manager", appauthor=False))
    cache_dir.mkdir(parents=True, exist_ok=True)
    timestamp_file = cache_dir / "last_update_check"

    with open(timestamp_file, "w") as f:
        f.write(str(time.time()))


def check_for_updates(force: bool = False) -> Tuple[bool, Optional[str]]:
    """
    Check if update is available.

    Args:
        force: Force check even if recently checked

    Returns:
        Tuple of (update_available, latest_version)
    """
    if not force and not should_check_for_updates():
        return False, None

    latest = get_latest_version()

    if latest is None:
        return False, None

    record_update_check()

    if compare_versions(__version__, latest):
        return True, latest

    return False, latest


def get_update_message(latest_version: str) -> str:
    """
    Get formatted update notification message.

    Args:
        latest_version: Latest available version

    Returns:
        Formatted message string
    """
    return (
        f"╭─ Update Available ─────────────────────────────────╮\n"
        f"│ New version: {latest_version} (you have {__version__})               │\n"
        f"│ Run: pip install --upgrade mcp-manager           │\n"
        f"│ Or: uv pip install --upgrade mcp-manager         │\n"
        f"╰────────────────────────────────────────────────────╯"
    )
