#!/usr/bin/env python3
"""
Optional FastMCP Server for Garissa County NBSOS Spatial Intelligence
Directorate of ICT and GIS, County Government of Garissa (james.mukoma@garissa.go.ke)
-------------------------------------------------------------------------------------
Note: The web portal runs directly on FastAPI (server.py) for fastest browser performance.
Use this MCP server when you want AI desktop clients (Antigravity, Claude Desktop, IDEs)
to directly query Garissa's verified Final December 2026 NBSOS layers & tree-planting zones.
"""

import json
from pathlib import Path

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    raise SystemExit("Install mcp (`pip install mcp`) to run the optional Garissa NBSOS MCP server.")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

mcp = FastMCP("garissa-nbsos-gis")


@mcp.tool()
def get_mca_scenario_summary(scenario: str = "equal_weight") -> str:
    """Get verified hectares & shares for one of Garissa's 6 final NBSOS MCA scenarios:
    flood_heavy, heat_heavy, equal_weight, biodiversity_heavy, erosion_heavy, health_rec_heavy."""
    stats = json.loads((DATA_DIR / "final_nbsos_stats.json").read_text())
    return json.dumps(stats.get("mca_scenarios", {}).get(scenario, {"error": "Unknown scenario"}), indent=2)


@mcp.tool()
def get_tree_planting_zones(top_n: int = 12) -> str:
    """Return the top priority tree-planting zones in Garissa Town with coordinates,
    hectares, seedling targets, nearest school/borehole, and Prosopis risk flags."""
    zones = json.loads((DATA_DIR / "tree_planting_zones.json").read_text())
    return json.dumps(zones[:max(1, min(top_n, len(zones)))], indent=2)


@mcp.tool()
def get_groundtruthing_audit() -> str:
    """Return the spatial ground-truthing audit including CRS repairs, building floodplain exposure,
    Prosopis juliflora (Mathenge) riparian verification area, and institutional hazard exposure."""
    audit = json.loads((DATA_DIR / "groundtruthing_audit.json").read_text())
    return json.dumps(audit, indent=2)


if __name__ == "__main__":
    mcp.run()
