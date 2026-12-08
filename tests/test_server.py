"""Tests for the MCP server integration."""

import pytest

from osdu_mcp_toolkit.server import mcp


def test_server_instance():
    """Test that server instance is created correctly."""
    assert mcp is not None
    assert mcp.name == "OSDU MCP Toolkit"


@pytest.mark.asyncio
async def test_tools_registered():
    """Exactly the health check and the typed search tools are registered."""
    names = {tool.name for tool in await mcp.list_tools()}

    assert names == {
        "health_check",
        "query_wells",
        "query_well_trajectories",
        "query_well_logs",
        "query_well_marker_sets",
        "query_seismic_trace_data",
        "query_seismic_datasets",
        "query_available_dataspaces",
        "query_dataspace_files",
    }


@pytest.mark.asyncio
async def test_resources_registered():
    """Only the quick-start reference ships as a resource."""
    uris = {str(resource.uri) for resource in await mcp.list_resources()}

    assert uris == {"reference://quick-start-workflows.md"}
