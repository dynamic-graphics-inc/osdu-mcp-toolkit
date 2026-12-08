"""OSDU MCP Toolkit - MCP server for OSDU platform integration."""

from importlib.metadata import version

from .prompts import guide_search_patterns

__version__ = version("osdu-mcp-toolkit")
__all__ = ["guide_search_patterns"]
