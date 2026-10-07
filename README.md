![Garissa NBSOS](assets/tovutech-banner.svg)

<p align="center">
  <a href="https://jmsmuigai.github.io/Garissa-Nature-Based-Solutions/"><img alt="Status: Live demo" src="https://img.shields.io/badge/status-live%20demo-22C55E?style=for-the-badge"></a>
  <img alt="Open science" src="https://img.shields.io/badge/open-science-22D3EE?style=for-the-badge">
  <img alt="Python" src="https://img.shields.io/badge/Python-pysheds%20·%20GeoPandas-8B5CF6?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Leaflet" src="https://img.shields.io/badge/Leaflet-Chart.js-EC4899?style=for-the-badge&logo=leaflet&logoColor=white">
  <a href="https://www.tovutech.com/projects/nbsos/"><img alt="Case study" src="https://img.shields.io/badge/case%20study-tovutech.com-F97316?style=for-the-badge"></a>
  <a href="https://jmsmuigai.github.io/Garissa-Nature-Based-Solutions/"><img alt="Live demo" src="https://img.shields.io/badge/live%20demo-GitHub%20Pages-0A0F2C?style=for-the-badge&logo=github"></a>
</p>

## What it is

**Garissa NBSOS — *From Laghas to Lifelines*** is an open-science web platform for Garissa County's **Nature-Based Solutions Opportunity Scan (NBSOS) 2026**, prepared for the World Bank GFDRR / University of Turku / ESA NBSOS Scale-Up inception in Garissa (24 September 2026).

Garissa suffers both flash floods and drought. The platform maps where lagha (seasonal river) and Tana River floods hit, screens candidate sites where flood water could be captured with nature-based solutions (sand dams, hafirs, water pans, check dams, spreading bunds), and adds El Niño 2026 early-warning views and a trilingual community manual. It is meant for county planners, project partners and communities. **All candidate sites are indicative** and must be validated with communities, WRA, NEMA and County Water before design.

*County Government of Garissa · Directorate of ICT & E-Government.*

## Highlights

| Page | What it does |
|---|---|
| 🏠 `index.html` | Introduction, the floods-vs-drought paradox, live ECMWF vs GFS chart, NBS families, inception countdown |
| 🗺️ `map.html` | Map dashboard: 8 basemaps and 35+ layers — county and sub-county boundaries, schools and health facilities coloured by flood exposure, UNOSAT flood extents 2023/2024, affected buildings, classified laghas, Garissa Town drainage, NBS sites, diversion channels, Seven Forks dams and flood-wave route, elevation, slope, land cover, population, NASA IMERG rain; El Niño runoff simulator, search, measure, share-a-view, print |
| 🌱 `nbs-plan.html` | Diversion concept, portfolio charts, sortable register of the 76 candidate sites (CSV/GeoJSON download), roadmap, financing, safeguards |
| 🌧️ `elnino.html` | ECMWF / GFS / ICON 16-day forecasts for 9 locations, upper-Tana catchment totals, ECMWF ensemble probabilities, GloFAS Tana discharge, ReliefWeb/GDACS alert feed, optional Gemini briefing in EN/SO/SW |
| 🌊 `floods.html` | UNOSAT statistics, exposure charts, High / Very High exposure schools and clinics |
| 🎯 `impact.html` | 12-indicator KPI framework with baselines, theory of change, risks |
| 🗣️ `community.html` | Community manual in English, Af-Soomaali and Kiswahili |
| 🔬 `open-science.html` | Workflow, live APIs, data catalogue with licences, QGIS / GEE / Colab code, methods and limits |
| 🖼️ `gallery.html` · ℹ️ `about.html` | Publication maps, map atlas, field photos, AI image studio; NBSOS method, timeline and partners |
| 🤖 AI assistant | Floating chat on every page (EN / SO / SW) grounded in `data/knowledge_base.md`; falls back to an offline FAQ when the local server or key is unavailable |

### Pipeline results (from `data/stats.json`)

- **Floods (UNOSAT):** ~198,410 ha of flood water inside the county on 24–28 Nov 2023; 6,480 potentially affected buildings in Garissa City and 4,539 in Dadaab (Nov 2023); 3,377 flood-affected buildings in Garissa Town on 5 May 2024.
- **Laghas:** 13,923 km of SRTM-derived channels (catchment ≥ 15 km²) in four classes; 1,865 km rated Very High and 2,501 km High flash-flood hazard.
- **Exposure:** 84 of 267 surveyed schools and 28 of 87 health facilities at High or Very High flood exposure.
- **NBS screening:** 76 candidate sites (14 hafirs, 8 Garissa Town interception sites, 16 sand dams, 16 diversion-fed water pans, 12 check-dam / regreening, 10 spreading-bund sites) plus 48 indicative diversion channels (~64 km).
- **Seven Forks:** ~7,100 km² SRTM catchment above Masinga and 11,860 km² above Kiambere; ~323 km river distance Kiambere → Garissa (spill wave ~60–110 h).

These are screening-level GIS estimates derived from SRTM 30 m and UNOSAT data, not engineering studies.

## How it works

```mermaid
flowchart LR
    A[SRTM 30 m DEM] --> B[pipeline 01–05<br/>pysheds flow routing<br/>lagha + Tana channels]
    U[UNOSAT flood extents<br/>2023 · 2024] --> C[pipeline 06–08<br/>layers + exposure]
    R[County registers<br/>schools · health · water] --> C
    B --> C
    C --> D[pipeline 09–12<br/>NBS site screening<br/>Garissa Town · Seven Forks]
    D --> E[(data/*.geojson<br/>stats.json)]
    E --> F[Static web pages<br/>Leaflet + Chart.js]
    M[Open-Meteo · GloFAS<br/>ReliefWeb · GDACS] --> F
    F <--> S[server.py<br/>optional Gemini gateway]
    E --> Q[QGIS project + GEE app]
```

## Tech stack

| Area | Tools |
|---|---|
| Analysis pipeline | Python, GeoPandas, Rasterio, pysheds, Shapely, pyproj, pandas, matplotlib, Pillow |
| Web | HTML/CSS/JavaScript, Leaflet + MarkerCluster, Chart.js (vendored in `vendor/`) |
| Server (optional) | `server.py` — Python standard library only; serves the site and proxies Gemini calls |
| Desktop / cloud GIS | QGIS (`qgis/garissa_nbsos_qgis.py`), Google Earth Engine (`gee/garissa_nbsos_gee.js`), Colab notebook |
| Live data | Open-Meteo (ECMWF IFS, GFS, ICON, ensemble, GloFAS), NASA GIBS, ReliefWeb, GDACS |

## Getting started

**Browse:** https://jmsmuigai.github.io/Garissa-Nature-Based-Solutions/ (static mode — maps, charts and live forecasts work; AI assistant runs in offline-FAQ mode).

**Run locally with the AI features:**

```bash
git clone https://github.com/jmsmuigai/Garissa-Nature-Based-Solutions.git
cd Garissa-Nature-Based-Solutions
cp .env.example .env          # then set GEMINI_API_KEY=... (optional)
python3 server.py             # opens http://localhost:8000
```

On macOS you can double-click `Start_NBSOS.command`. The server needs no installs.

Server endpoints: `GET /api/status`, `POST /api/chat`, `POST /api/translate`, `GET /api/briefing?lang=en|so|sw` (cached 3 h), `POST /api/generate-image`, `GET /api/feeds` (cached 1 h).

**Rebuild the layers:**

```bash
pip install -r pipeline/requirements.txt
bash pipeline/run_pipeline.sh
```

The pipeline expects the raw GARISSADRM source files (SRTM tiles, UNOSAT zips, county registers, LUC2010, WorldPop) in the parent folder; they are not included in this repository.

**Other tools**

- Images: Gallery → AI image studio, or `python3 tools/generate_images.py --all`.
- Translations: `python3 tools/translate_manual.py`.
- QGIS: *Plugins → Python Console → Show Editor* → open `qgis/garissa_nbsos_qgis.py` → Run.
- New flood maps: add the UNOSAT zip to `OUTPUT/hdx_data/` (or export Sentinel-1 floods from the GEE app) and rerun the pipeline.

### Folder structure

```
├── *.html (10 pages) · server.py · Start_NBSOS.command · .env.example
├── css/ · js/ (common, map, elnino, chatbot) · vendor/ (leaflet, markercluster, chartjs)
├── data/        GeoJSON layers, stats.json, knowledge_base.md, nbs_candidate_sites.csv
├── assets/      logo, field photos, overlays, map atlas, generated images
├── pipeline/    reproducible analysis 01…13 + run_pipeline.sh + requirements.txt
├── qgis/ · gee/ · notebooks/Garissa_NBSOS_Story.ipynb · tools/
└── _archive_gemini_v1/   earlier prototype pages, kept for reference
```

## Data & privacy

UNOSAT/UNITAR flood analyses FL20231124KEN and FL20240426KEN (HDX, CC BY-IGO) · NASA SRTM (public domain) · HydroSHEDS · RCMRD/KFS LUC2010 · WorldPop 2019 (CC BY 4.0) · ESA WorldCover (CC BY 4.0) · Open-Meteo: ECMWF IFS, NOAA GFS, DWD ICON, GloFAS (CC BY 4.0) · NASA GIBS · OpenStreetMap / CARTO / Esri / OpenTopoMap basemaps · County Government of Garissa GIS (schools and HCF WASH surveys, water pans, boreholes, sub-counties) · KMD, NDMA, NOAA CPC, FEWS NET, Kenya Red Cross, KenGen (via press) for context statistics.

- Facility layers hold facility-level attributes; personal data is not committed to this repository.
- With the local server running, chat and translation text is sent to Google's Gemini API.

## Status & roadmap

**Status:** live demo on GitHub Pages, built as a screening and engagement tool for the NBSOS inception. Site candidates and statistics are indicative.

Possible next steps:
- Field validation of candidate sites with communities and technical agencies.
- Add OND 2026 flood extents (UNOSAT / Sentinel-1) and rerun exposure.
- Make the pipeline self-contained (download inputs instead of relying on a parent folder).
- Add a `LICENSE` file matching the stated MIT licence.

## Security

See [SECURITY.md](SECURITY.md). Keys live only in `.env`, and every AI call goes through `server.py`. A key hard-coded in an earlier prototype has been removed and should be rotated.

## Licence

Code: MIT (as stated by the project; a `LICENSE` file is still to be added). © 2026 County Government of Garissa. Data remain under their original licences listed above.

---

<p align="center">
  <b>Built by James M. Mburu · TovuTech Limited</b><br>
  <a href="https://www.tovutech.com">https://www.tovutech.com</a> · <a href="mailto:intelligence@tovutech.com">intelligence@tovutech.com</a><br>
  📖 Case study: <a href="https://www.tovutech.com/projects/nbsos/">tovutech.com/projects/nbsos</a>
</p>
