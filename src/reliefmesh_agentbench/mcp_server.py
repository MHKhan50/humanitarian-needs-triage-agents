"""reliefmesh-agentbench as an MCP server, so other agents and MCP clients can use its tools.

    python -m reliefmesh_agentbench.mcp_server

Tools are read from reliefmesh-agentbench's own commands (reliefmesh_agentbench.cli, reliefmesh_agentbench.inbox, reliefmesh_agentbench.ops_cli); commands that serve,
send, publish or delete are not offered. See agent_mcp.py.
"""

from __future__ import annotations

from .agent_mcp import serve, tools_for

ENTRIES = ["reliefmesh_agentbench.cli:main", "reliefmesh_agentbench.inbox:main", "reliefmesh_agentbench.ops_cli:main"]
NAME = "reliefmesh-agentbench"
VERSION = "0.1.0"


def main() -> None:
    serve(NAME, VERSION, ENTRIES[0], tools_for(ENTRIES))


if __name__ == "__main__":
    main()
