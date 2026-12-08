from enum import Enum


class OSMCPService(Enum):
    """OSDU service identifiers, valued by their base URL path."""

    SEARCH = "/api/search/v2"
    RESERVOIRDDMS = "/api/reservoir-ddms/v2"


def get_service_info_endpoint(service: OSMCPService) -> str:
    """Get the info/health endpoint for a given OSDU service."""
    return f"{service.value}/info"
