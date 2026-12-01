"""fallback.py: hidden tools leave the listing and stay reachable.

Mechanism tests run on a small local FastMCP; the shared `server.mcp` is never
modified, so the rest of the suite keeps seeing every tool. No credentials or
network needed.
"""

import asyncio

import pytest
from fastmcp import Client, FastMCP
from fastmcp.exceptions import ToolError

from databricks_mcp_server import fallback


def _fresh(hidden):
    mcp = FastMCP("t")

    @mcp.tool
    def alpha(x: int) -> int:
        """Alpha."""
        return x + 1

    @mcp.tool
    def beta() -> str:
        """Beta."""
        return "b"

    @mcp.tool
    def gamma() -> str:
        """Gamma."""
        return "g"

    fallback.install(mcp, hidden)
    return mcp


async def _listed(mcp):
    async with Client(mcp) as c:
        return {t.name for t in await c.list_tools()}


def test_hidden_tools_leave_the_listing_and_fallback_appears():
    names = asyncio.run(_listed(_fresh({"alpha", "beta"})))
    assert "alpha" not in names
    assert "beta" not in names
    assert "databricks_call" in names
    assert "gamma" in names


def test_fallback_returns_schema_when_args_omitted():
    mcp = _fresh({"alpha"})

    async def go():
        async with Client(mcp) as c:
            r = await c.call_tool("databricks_call", {"name": "alpha"})
            return r.structured_content

    out = asyncio.run(go())
    assert out["name"] == "alpha"
    assert "x" in out["input_schema"]["properties"]


def test_fallback_runs_the_hidden_tool():
    mcp = _fresh({"alpha"})

    async def go():
        async with Client(mcp) as c:
            r = await c.call_tool(
                "databricks_call", {"name": "alpha", "args": {"x": 1}}
            )
            return r.data

    assert asyncio.run(go()) == 2


def test_fallback_refuses_a_listed_tool():
    """A listed tool may be hook-gated by name; the fallback must not bypass it."""
    mcp = _fresh({"alpha"})

    async def go():
        async with Client(mcp) as c:
            await c.call_tool("databricks_call", {"name": "gamma", "args": {}})

    with pytest.raises(ToolError, match="not a hidden tool"):
        asyncio.run(go())


def test_empty_list_changes_nothing():
    assert asyncio.run(_listed(_fresh(set()))) == {"alpha", "beta", "gamma"}


def test_unknown_name_in_list_fails_loudly():
    with pytest.raises(ValueError, match="do not exist"):
        _fresh({"no_such_tool"})


def test_shipped_list_names_real_tools():
    """Read-only check against the real server object; install is NOT called."""
    from databricks_mcp_server.server import mcp as real

    known = {
        k.split(":", 1)[1].split("@", 1)[0]
        for k in real.local_provider._components
        if k.startswith("tool:")
    }
    assert fallback.load_hidden() <= known
    assert fallback.FALLBACK not in known
