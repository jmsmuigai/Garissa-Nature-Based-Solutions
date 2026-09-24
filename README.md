# Garissa NBSOS — *From Laghas to Lifelines*

**County Government of Garissa · Directorate of ICT & E-Government · Nature-Based Solutions Opportunity Scan (NBSOS) 2026**

This is an open-science web platform built for the World Bank GFDRR / University of Turku / ESA **NBSOS Scale-Up** in Garissa (inception meeting: 24 September 2026). It covers:

- lagha flash floods and Tana River floods
- a simulated scenario for turning flood water into water security with **nature-based solutions**
- El Niño 2026 early warning with live ECMWF and GFS feeds
- a trilingual community manual (English, Af-Soomaali, Kiswahili) and a multilingual AI assistant

---

## 1. Quick start (2 minutes)

1. **Add your Gemini key.** Copy `.env.example` to `.env` in this folder and paste a **new, rotated** key:
   `GEMINI_API_KEY=...`
   If there is no `.env` here, the server falls back to `GARISSADRM/.env` (`GOOGLE_API_KEY`).
2. **Start the platform.** Double-click `Start_NBSOS.command` on macOS, or run:
   ```bash
   cd "~/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS"
   python3 server.py
   ```
3. Your browser opens at **http://localhost:8000**. The server uses only the Python standard library, so nothing needs installing.

> ⚠️ **Security:** the earlier prototype had a Gemini key written into `chatbot.js` and `build_nbsos_data.py`. Anyone who opened those files or the web page could read it. **Rotate that key in Google AI Studio.** In this version, keys live only in `.env` and every AI call goes through `server.py`.

## 2. Pages

| Page | What it does |
|---|---|
| `index.html` | Introduction, the Garissa paradox (floods vs drought), how it works, live ECMWF vs GFS chart, NBS families, benefits, partners, inception countdown |
| `map.html` | **Map dashboard**: 8 basemaps (Hybrid, Google Hybrid, Terrain, Dark, Light, Sentinel-2, NASA "yesterday", OSM) and 35+ layers. Toggle the county boundary (glowing multi-colour), sub-counties (colour-coded, click for statistics), schools and health facilities (all survey attributes, coloured by flood exposure), UNOSAT flood extents 2023/2024, affected buildings, classified laghas (by class or by hazard), Garissa Town drainage and catchments, NBS sites, animated diversion channels, Seven Forks dams and flood-wave route, elevation, slope, LULC, population, ESA WorldCover and NASA IMERG rain. Also: El Niño runoff simulator, search, measure, share-a-view link, print. |
| `nbs-plan.html` | Diversion concept diagram, portfolio charts, sortable register of the 76 sites (CSV/GeoJSON download), NBS families table, land degradation actions, roadmap, financing, safeguards |
| `elnino.html` | Live answers to **when rains, when floods, will Seven Forks spill**. ECMWF / GFS / ICON 16-day forecasts for 9 locations, upper-Tana catchment totals, ECMWF 51-member ensemble probabilities, GloFAS Tana discharge, model discourse, auto-updating alert feed (curated + ReliefWeb/GDACS), Gemini briefing in EN/SO/SW, action ladder, history, dam table |
| `floods.html` | UNOSAT statistics, exposure charts, sub-county profile, list of High / Very High exposure schools and clinics, field photos |
| `impact.html` | Objectives, a 12-indicator KPI framework with baselines, gaps, theory of change, community benefits, risks |
| `community.html` | Community manual in English, Af-Soomaali and Kiswahili, with a Gemini re-translate button, print-all and download |
| `open-science.html` | Workflow and folder structure, live APIs, data catalogue (31 datasets with licences), QGIS / GEE / Colab code, methods and limits |
| `gallery.html` | 12 new publication maps, the earlier 40-map atlas, field photos, AI illustrations, and an **AI image studio** |
| `about.html` | NBSOS method, process timeline (from the partner emails), partners, suggested AOI and NBS families |

A floating **AI assistant** (county crest button, bottom right) appears on every page. It answers in English, Somali or Kiswahili, uses the platform's own statistics and knowledge base (`data/knowledge_base.md`), and falls back to an offline FAQ.

## 3. Key results (computed by the pipeline)

- **Floods (UNOSAT):** about 198,410 ha of flood water inside the county on 24–28 Nov 2023. 6,480 potentially affected buildings in Garissa City and 4,539 in Dadaab (Nov 2023). 3,377 flood-affected buildings in Garissa Town on 5 May 2024, which is the latest UNOSAT mapping of the town.
- **Laghas:** 13,923 km of SRTM-derived channels (catchment ≥ 15 km²) in four classes: I Major (≥2,000 km²) 1,718 km; II Large 2,346 km; III Medium 4,588 km; IV Minor 5,271 km. Flash-flood hazard: Very High 1,865 km, High 2,501 km.
- **Exposure:** 84 of 267 surveyed schools and 28 of 87 health facilities are at High or Very High flood exposure.
- **NBS:** 76 candidate sites: 14 detention basins (hafirs), 8 Garissa Town interception sites, 16 sand dams, 16 diversion-fed water pans, 12 check-dam / regreening sites and 10 spreading-bund sites. There are also 48 indicative diversion channels (about 64 km) and Tana riparian priority reaches.
- **Seven Forks:** SRTM catchment of about 7,100 km² above Masinga (published figure about 7,335 km²) and 11,860 km² above Kiambere. The river distance from Kiambere to Garissa is about 323 km, so a spill wave takes 60–110 h to arrive.

All candidate sites are **indicative**. They must be validated with communities, WRA, NEMA and County Water before design.

## 4. Folder structure

```
NBSOS/
├── *.html (10 pages) · server.py · Start_NBSOS.command · .env.example · README.md
├── css/style.css · js/(common, map, elnino, chatbot).js · vendor/(leaflet, markercluster, chartjs)
├── data/        30+ GeoJSON layers, stats.json, knowledge_base.md, image_prompts.json, nbs_candidate_sites.csv
├── assets/img   logo, field photos, AI illustrations · assets/overlays (webp rasters) · assets/maps (atlas) · assets/generated (Gemini images)
├── pipeline/    reproducible analysis (01…13 + run_pipeline.sh + requirements.txt)
├── qgis/garissa_nbsos_qgis.py   one-click styled QGIS project + A3 layout
├── gee/garissa_nbsos_gee.js     Earth Engine app (Sentinel-1 floods, CHIRPS anomaly, NDVI, suitability)
├── notebooks/Garissa_NBSOS_Story.ipynb   Colab story notebook (reads data from Google Drive)
├── tools/generate_images.py · tools/translate_manual.py
└── _archive_gemini_v1/          the previous Gemini-built pages, kept for reference
```

## 5. Updating & automation

- **Live feeds:** forecasts, ensemble, GloFAS and the ReliefWeb/GDACS feed refresh every time a page opens. The AI briefing is cached for 3 hours.
- **Images:** press *Generate* in the Gallery → AI image studio, or run `python3 tools/generate_images.py --all`. Schedule it weekly with cron or launchd for auto-updates. Pages pick up new images automatically.
- **Translations:** press *Re-translate* on the Community page, or run `python3 tools/translate_manual.py`.
- **New flood maps (e.g. OND 2026):** add the UNOSAT zip to `OUTPUT/hdx_data/`, or export Sentinel-1 floods from the GEE app, then run `pipeline/run_pipeline.sh`.
- **QGIS:** Plugins → Python Console → Show Editor → open `qgis/garissa_nbsos_qgis.py` → Run.

## 6. Data sources & licences

UNOSAT/UNITAR flood analyses FL20231124KEN and FL20240426KEN (HDX, CC BY-IGO) · NASA SRTM (public domain) · HydroSHEDS · RCMRD/KFS LUC2010 · WorldPop 2019 (CC BY 4.0) · ESA WorldCover (CC BY 4.0) · Open-Meteo: ECMWF IFS, NOAA GFS, DWD ICON, GloFAS (CC BY 4.0) · NASA GIBS · OpenStreetMap / CARTO / Esri / OpenTopoMap basemaps · County Government of Garissa GIS (schools and HCF WASH surveys, water pans, boreholes, sub-counties) · KMD, NDMA, NOAA CPC, FEWS NET, Kenya Red Cross, KenGen (via press) for context statistics.

Code: MIT. © 2026 County Government of Garissa.
