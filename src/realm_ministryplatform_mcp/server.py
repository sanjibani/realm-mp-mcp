"""realm_ministryplatform_mcp MCP server.

Exposes RealmMinistryplatform's API as MCP tools so Claude / Cursor / any MCP client
can read and write resources.

Quick start:
    pip install -e .
    export REALM_MP_API_KEY=...
    realm_ministryplatform_mcp
"""
from __future__ import annotations

import json
import sys
from typing import Any

import structlog
from mcp.server.fastmcp import FastMCP

from .client import RealmMinistryplatformClient
from .exceptions import (
    RealmMinistryplatformAPIError,
    RealmMinistryplatformAuthError,
    RealmMinistryplatformConnectionError,
    RealmMinistryplatformError,
    RealmMinistryplatformNotFoundError,
    RealmMinistryplatformRateLimitError,
)

log = structlog.get_logger(__name__)


def _format_error(e: Exception) -> str:
    """Render any RealmMinistryplatform error as a human-readable MCP tool response."""
    if isinstance(e, RealmMinistryplatformAuthError):
        return (
            "Authentication failed against RealmMinistryplatform. "
            f"Check REALM_MP_API_KEY. Details: {e}"
        )
    if isinstance(e, RealmMinistryplatformNotFoundError):
        return f"Resource not found: {e}"
    if isinstance(e, RealmMinistryplatformRateLimitError):
        wait = f" Retry in {e.retry_after}s." if e.retry_after else ""
        return f"RealmMinistryplatform rate limit hit.{wait} Slow down."
    if isinstance(e, RealmMinistryplatformConnectionError):
        return f"Network failure talking to RealmMinistryplatform: {e}"
    if isinstance(e, RealmMinistryplatformAPIError):
        request_id = f" (request_id: {e.request_id})" if e.request_id else ""
        return f"RealmMinistryplatform API error (HTTP {e.http_status}){request_id}: {e}"
    if isinstance(e, RealmMinistryplatformError):
        return f"RealmMinistryplatform error: {e}"
    return f"Unexpected error: {e!r}"


def _json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str, ensure_ascii=False)


mcp = FastMCP(
    "realm_ministryplatform_mcp",
    instructions=(
        "Tools for RealmMinistryplatform — <one-line description>. "
        "Read and create <resources>. "
        "<Auth description>."
    ),
)


def _client() -> RealmMinistryplatformClient:
    return RealmMinistryplatformClient()


# --- Diagnostic ------------------------------------------------------------


@mcp.tool()
async def health_check() -> str:
    """Verify credentials work. If this fails, all other tools will too."""
    try:
        # Call the simplest list/read endpoint — replace with your own.
        await _client()._request("GET", "/")
        return _json({"status": "ok"})
    except RealmMinistryplatformError:
        # Re-raise so FastMCP sets isError=true on the wire response.
        # Returning the error string (OLD pattern) makes the agent
        # retry indefinitely because it can't tell the tool failed.
        raise


# --- Tool stubs (replace with your real endpoints) -------------------------
#
# Tool pattern (see server.py in practicepanther-mcp for ~25 worked examples):
_TOOL_PATTERN = """
@mcp.tool()
async def list_<resources>(...) -> str:
    \"\"\"<one-line>. <when to use>. <example>.\"\"\"
    try:
        return _json(await _client().list_<resources>(...))
    except RealmMinistryplatformError as e:
        return _format_error(e)
"""
# Remove the example above; it's documentation for you, not a tool to register.
del _TOOL_PATTERN
#


def main() -> None:
    try:
        mcp.run()
    except RealmMinistryplatformAuthError as e:
        log.error("server.auth_failed_on_start", error=str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
