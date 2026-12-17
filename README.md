# 🛡️ Garissa Living Shield — Nature-Based Solutions & Community Early Warning Portal

**Owned by:** County Government of Garissa  
**Executed by:** Directorate of ICT and GIS, County Government of Garissa  
**Feedback & Contact:** `james.mukoma@garissa.go.ke`  
**Live Portal (GitHub Pages):** https://jmsmuigai.github.io/Garissa-Nature-Based-Solutions/  
**Interactive Colab Story:** [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/jmsmuigai/Garissa-Nature-Based-Solutions/blob/main/notebooks/Garissa_NBSOS_Story.ipynb)

---

## Mission
Equip the people of Garissa with the knowledge, practical skills, and spatial tools required to understand **Nature-Based Solutions (NbS)**, interpret **early warning information**, and promote **timely, community-led actions** before disasters occur — fully accessible in **English & Af-Soomaali**.

## Key Verified Findings (Final December 2026 Spatial Delivery)
| Spatial Metric | Verified Final Result | Significance |
|---|---|---|
| **Urban AOI (10m Resolution)** | **91.6 km²** (9,160 ha) | Pluvial flood, urban heat, biodiversity, health/rec & erosion scan |
| **Catchment AOI** | **9,822.1 km²** | Upstream–downstream fluvial & lagha hydrology |
| **Urban NbS Creation Potential** | **1,032.79 ha** | Open Green Spaces dominate **59%–78%** across all 6 MCA scenarios |
| **1,500-yr Floodplain Protection** | **979.68 ha** (+113.57 ha creation) | Natural riparian sponge along western & southern River Tana |
| **Urban Buildings Audited (CRS Fixed)** | **6,769** (**928** in floodplain) | Missing `EPSG:32737` repaired; 13.7% face fluvial flood exposure |
| **Prosopis (Mathenge) Audit Flag** | **66.02 ha** (51.3% of protection) | Riparian NDVI confounding zone requiring field verification & native replanting |
| **Top 12 Tree-Planting Zones** | **90.93 ha** (**27,279 seedlings**) | Verified non-building hotspots with nearest borehole & native Somali species |
| **Catchment River Renaturation** | **17,772.3 ha** | Restoring seasonal watercourses (*laghas*) north of River Tana |

## Portal Capabilities
- **Modern Bilingual UI (English + Af-Soomaali):** Dual-visible `EN + SO`, `English`, and `Soomaali` modes; mobile-first corporate design using the polished 3D Garissa County Crest colors (Terracotta `#8C2D0D`, Forest Green `#1E5631`, Royal Gold `#C99738`); native Light & Dark themes.
- **Interactive GIS Atlas (`map.html`):** All 21 final NBSOS WebP raster overlays (exact QML palettes) + independent checkbox layers for **Schools (267)**, **Hospitals & Health Facilities (87)**, **Boreholes (190)**, **Water Pans (322)**, **Buildings (6,769)**, **Waterways**, **Laghas (1,540)**, **1,500-yr Floodplain**, and **Top 12 Tree-Planting Zones**.
- **Data Analysis & Tree-Planting Pages (`analytics.html`, `tree-planting.html`):** Interactive Chart.js dashboards, ground-truthing audit tables, and downloadable publication **PDF Reports** (`assets/reports/`).
- **Agentic Gemini AI Advisor (`server.py`):** FastAPI backend with Gemini 2.5 Flash grounded in verified final data + automatic local Ollama (`gemma4:e4b` / `qwen3.5:9b`) fallback + live **Google Earth Engine (`garissadrm`)** telemetry.
- **QGIS, GEE, Colab & Optional MCP:**
  - `qgis/garissa_nbsos_qgis.py` — One-click QGIS 3.28+ Python Console loader with official `.qml` styles
  - `gee/garissa_nbsos_gee.js` — Sentinel-2 NDVI, Prosopis riparian proxy, Landsat-9 LST & CHIRPS script
  - `notebooks/Garissa_NBSOS_Story.ipynb` — Interactive Google Colab story notebook
  - `mcp_server/garissa_nbsos_mcp.py` — Optional FastMCP server for AI desktop clients

## Quick Start (Local Python FastAPI Server)
```bash
cp .env.example .env   # Add your GOOGLE_API_KEY
python3 server.py      # Or double-click Start_NBSOS.command on macOS
# Open http://127.0.0.1:8000
```

## Acknowledgements
Owned and operated by the **County Government of Garissa**. Technical methodology and baseline Earth Observation scan inputs from the World Bank GFDRR/GPNBS NBSOS framework, European Space Agency (ESA), and University of Turku are gratefully acknowledged, alongside KMD, NDMA, WRA, NEMA, Kenya Red Cross, Garissa University, and Garissa Ward communities.

---
*This system and data analysis has been done by the Directorate of ICT and GIS, County Government of Garissa. Any feedback to be sent to james.mukoma@garissa.go.ke.*
