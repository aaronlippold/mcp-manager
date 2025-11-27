"""Tests for package version handling."""

from unittest.mock import patch

import mcp_manager


def test_version_from_metadata():
    """Test version loaded from package metadata."""
    # Should load from installed package
    assert hasattr(mcp_manager, "__version__")
    assert isinstance(mcp_manager.__version__, str)
    assert mcp_manager.__version__ == "0.3.0"


def test_version_fallback_on_error():
    """Test version falls back to hardcoded when metadata unavailable."""
    # Force the exception path
    with patch("importlib.metadata.version", side_effect=Exception("Not installed")):
        # Reload to trigger fallback
        import importlib

        importlib.reload(mcp_manager)

        # Should still have version (fallback)
        assert mcp_manager.__version__ == "0.3.0"
