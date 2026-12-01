"""Hide rarely used tools from the MCP listing; keep them callable.

Every tool name this server lists is sent to every Claude Code session that
connects, used or not (james-is-an-ai#3599: many names, most never
called). `hidden_tools.txt` names the ones to leave out. They stay registered
on the provider and are reached through one tool, `databricks_call`.

Applied in `run_server.main()` at serve time, not at import: the test suite resolves every tool
through `server.mcp`, and a hidden tool must stay testable.

`databricks_call` refuses any name that is not hidden. A tool still listed may
be gated by a Claude Code hook that matches its name; reaching it through the
fallback would skip that gate. The cut list (james-is-an-ai
`scripts/usage/cut_list.py`) keeps every gated name listed for the same reason.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

HIDDEN_FILE = Path(__file__).resolve().parent.parent / "hidden_tools.txt"
FALLBACK = "databricks_call"


def load_hidden(path: Path = HIDDEN_FILE) -> set[str]:
    """Tool names, one per line; `#` starts a comment."""
    if not path.exists():
        return set()
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        name = line.split("#", 1)[0].strip()
        if name:
            names.add(name)
    return names


def install(mcp, hidden: set[str]) -> None:
    """Disable `hidden` on `mcp` and register the fallback that reaches them."""
    if not hidden:
        return
    provider = mcp.local_provider
    known = {
        key.split(":", 1)[1].split("@", 1)[0]
        for key in provider._components
        if key.startswith("tool:")
    }
    unknown = hidden - known
    if unknown:
        raise ValueError(
            f"hidden_tools.txt names tools that do not exist: {sorted(unknown)}"
        )
    if FALLBACK in hidden:
        raise ValueError(f"{FALLBACK} cannot hide itself")
    names = sorted(hidden)
    mcp.disable(names=set(names))

    async def databricks_call(name: str, args: dict[str, Any] | None = None) -> Any:
        if name not in hidden:
            raise ValueError(
                f"{name!r} is not a hidden tool. Call mcp__databricks-smwlw__{name} directly "
                f"if it exists. Hidden tools: {', '.join(names)}"
            )
        tool = await provider.get_tool(name)
        if args is None:
            return {
                "name": name,
                "description": tool.description,
                "input_schema": tool.parameters,
            }
        return await tool.run(args)

    databricks_call.__doc__ = (
        "Call a Databricks tool that is left out of the tool listing because it is "
        "rarely used. Pass `name` alone (no `args`) to get its description and "
        "input schema; then pass `args` as that schema's object.\n\n"
        f"Hidden tools: {', '.join(names)}"
    )
    mcp.tool(databricks_call)
