#!/usr/bin/env python3
"""
Garissa County Nature-Based Solutions (NBSOS) — FastAPI Web Portal & Agentic AI Server
Directorate of ICT and GIS, County Government of Garissa (james.mukoma@garissa.go.ke)
--------------------------------------------------------------------------------------
Features:
  - Serves the full mobile-first bilingual (English + Af-Soomaali) web portal
  - Agentic Gemini AI (/api/agent, /api/chat) with spatial data tool-grounding &
    automatic local Ollama fallback (gemma4:e4b / qwen3.5:9b)
  - Real-time English <-> Af-Soomaali translation (/api/translate)
  - Live Open-Meteo + GloFAS early warning & Gemini community briefing (/api/briefing)
  - Live Google Earth Engine (garissadrm) Sentinel-2 NDVI & CHIRPS summary (/api/gee/summary)
  - Downloadable PDF Reports & CSV exports (/api/report/analysis, /api/report/tree-planting)
  - Live ReliefWeb & GDACS humanitarian feeds (/api/feeds)
"""

import os
import json
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
CACHE_DIR = DATA_DIR / "cache"
REPORT_DIR = ROOT / "assets" / "reports"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def load_env_file():
    for candidate in (ROOT / ".env", ROOT.parent / ".env"):
        if candidate.exists():
            for line in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v


load_env_file()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
GEMINI_MODELS = [
    os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
    "gemini-2.0-flash",
    "gemini-2.5-pro",
]
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODELS = ["gemma4:e4b", "qwen3.5:9b", "my-assistant:latest"]
GEE_PROJECT = os.environ.get("GEE_PROJECT", "garissadrm")


def load_json_safe(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default if default is not None else {}


FINAL_STATS = load_json_safe(DATA_DIR / "final_nbsos_stats.json", {})
TREE_ZONES = load_json_safe(DATA_DIR / "tree_planting_zones.json", [])
GT_AUDIT = load_json_safe(DATA_DIR / "groundtruthing_audit.json", {})
KNOWLEDGE_BASE = (DATA_DIR / "knowledge_base.md").read_text(encoding="utf-8") if (DATA_DIR / "knowledge_base.md").exists() else ""

app = FastAPI(
    title="Garissa County NBSOS Portal API",
    description="Nature-Based Solutions, Early Warning & Spatial Intelligence API — County Government of Garissa",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------- AGENT TOOLS & LLM HELPERS --------------------
def build_spatial_context(user_query: str) -> str:
    """Agentic retrieval: inspects the user's question and pulls exact matching spatial slices."""
    q = user_query.lower()
    slices = []
    if any(w in q for w in ("tree", "plant", "dhir", "geed", "seedling", "green", "park", "shade")):
        top5 = TREE_ZONES[:6]
        slices.append("TOP PRIORITY TREE-PLANTING ZONES IN GARISSA TOWN:\n" + json.dumps(top5, indent=1))
    if any(w in q for w in ("prosopis", "mathenge", "yuhuud", "ground", "verify", "school", "hospital", "clinic", "borehole", "building")):
        slices.append("GROUND-TRUTHING & INSTITUTIONAL AUDIT:\n" + json.dumps({
            "summary": FINAL_STATS.get("groundtruthing", {}),
            "top_schools": GT_AUDIT.get("top_schools", [])[:6],
            "top_health": GT_AUDIT.get("top_health", [])[:5],
        }, indent=1))
    if any(w in q for w in ("scenario", "mca", "flood", "heat", "erosion", "biodiversity", "catchment", "daad", "kulayl")):
        slices.append("MCA SCENARIOS & CATCHMENT SUMMARY:\n" + json.dumps({
            "mca_scenarios": FINAL_STATS.get("mca_scenarios", {}),
            "catchment_summary": FINAL_STATS.get("catchment_summary", {}),
        }, indent=1))
    if not slices:
        slices.append("CORE VERIFIED SUMMARY:\n" + json.dumps({
            "metadata": FINAL_STATS.get("metadata", {}),
            "groundtruthing": FINAL_STATS.get("groundtruthing", {}),
            "tree_planting_summary": FINAL_STATS.get("tree_planting_summary", {}),
        }, indent=1))
    return "\n\n".join(slices)


def call_gemini(prompt: str, system_instruction: str) -> Optional[Dict[str, str]]:
    if not GEMINI_API_KEY:
        return None
    for model in GEMINI_MODELS:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(GEMINI_API_KEY)}"
            payload = {
                "system_instruction": {"parts": [{"text": system_instruction}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.35, "maxOutputTokens": 1200},
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"text": text, "engine": f"gemini:{model}"}
        except Exception:
            continue
    return None


def call_ollama(prompt: str, system_instruction: str) -> Optional[Dict[str, str]]:
    for model in OLLAMA_MODELS:
        try:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
            }
            req = urllib.request.Request(
                f"{OLLAMA_URL}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = data.get("message", {}).get("content", "").strip()
            if text:
                return {"text": text, "engine": f"ollama:{model}"}
        except Exception:
            continue
    return None


def ask_ai(prompt: str, system_instruction: str) -> Dict[str, str]:
    res = call_gemini(prompt, system_instruction)
    if res:
        return res
    res = call_ollama(prompt, system_instruction)
    if res:
        return res
    return {
        "text": (
            "Offline Knowledge Mode: Garissa Town has 1,032.8 ha of verified NbS creation potential "
            "(Open Green Spaces dominate 59%–78% across scenarios), 979.7 ha of 1,500-yr floodplain protection, "
            "and 12 priority tree-planting zones (90.9 ha, 27,279 native seedlings like Qudhac, Neem, Raqay, and Moringa). "
            "Configure GEMINI_API_KEY in .env or start local Ollama for live conversational guidance."
        ),
        "engine": "offline-fallback",
    }


# -------------------- API SCHEMAS --------------------
class ChatRequest(BaseModel):
    message: str
    lang: str = "bi"  # en | so | bi (English + Somali together)
    history: Optional[List[Dict[str, str]]] = None


class TranslateRequest(BaseModel):
    text: str
    target_lang: str = "so"


# -------------------- API ROUTES --------------------
@app.get("/api/status")
def api_status():
    ollama_ok = False
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2) as r:
            ollama_ok = r.status == 200
    except Exception:
        pass

    gee_ok = False
    try:
        import ee
        ee.Initialize(project=GEE_PROJECT)
        gee_ok = True
    except Exception:
        pass

    return {
        "status": "ok",
        "owner": "County Government of Garissa",
        "directorate": "Directorate of ICT and GIS",
        "contact": "james.mukoma@garissa.go.ke",
        "gemini_configured": bool(GEMINI_API_KEY),
        "ollama_available": ollama_ok,
        "gee_available": gee_ok,
        "gee_project": GEE_PROJECT,
        "datasets_loaded": {
            "mca_scenarios": len(FINAL_STATS.get("mca_scenarios", {})),
            "tree_planting_zones": len(TREE_ZONES),
            "urban_buildings_fixed": FINAL_STATS.get("metadata", {}).get("buildings_count", 0),
        },
    }


@app.post("/api/agent")
@app.post("/api/chat")
def api_agent(req: ChatRequest):
    lang_directive = {
        "en": "Respond clearly in English. Be practical, accurate, and cite exact Garissa NBSOS figures.",
        "so": "Ku jawaab Af-Soomaali sax ah, fudud, oo la jaanqaadaya dhaqanka iyo deegaanka bulshada Garissa (isticmaal erayo sida Laga/Togga, Webiga Tana, Mathenge/Geed-yuhuud, Dhir-beeris, Digniin Hore).",
        "bi": "Respond bilingually: provide a concise, actionable answer in **English**, followed immediately by a clear **Af-Soomaali** summary for Garissa community members.",
    }.get(req.lang, "Respond clearly in English with a brief Af-Soomaali summary.")

    spatial_slice = build_spatial_context(req.message)
    sys_prompt = (
        "You are the Official Garissa County NBSOS & Early Warning AI Advisor, operated by the Directorate of ICT and GIS, "
        "County Government of Garissa. Your mission is to equip the people of Garissa with knowledge, practical skills, and "
        "community-led Nature-Based Solutions before disasters occur. NEVER exaggerate or invent statistics; ONLY quote numbers "
        "from the verified Final December 2026 spatial data below. Give step-by-step, locally viable guidance.\n\n"
        f"{lang_directive}\n\n"
        f"=== VERIFIED KNOWLEDGE BASE ===\n{KNOWLEDGE_BASE[:6000]}\n\n"
        f"=== LIVE SPATIAL QUERY RESULT ===\n{spatial_slice[:5000]}"
    )

    conv_text = ""
    if req.history:
        for turn in req.history[-6:]:
            role = turn.get("role", "user")
            conv_text += f"{role.upper()}: {turn.get('content', '')}\n"
    conv_text += f"USER: {req.message}"

    result = ask_ai(conv_text, sys_prompt)
    return {
        "reply": result["text"],
        "engine": result["engine"],
        "lang": req.lang,
        "grounded_data": True,
    }


@app.post("/api/translate")
def api_translate(req: TranslateRequest):
    target_name = "natural, culturally appropriate Somali (Af-Soomaali) used in Garissa County, Kenya" if req.target_lang == "so" else "clear English"
    sys_prompt = (
        f"Translate the following text into {target_name}. Preserve all numbers, place names (Garissa, Tana River, Makhanu, Riig, Lagha), "
        "and scientific accuracy. Output ONLY the translated text."
    )
    result = ask_ai(req.text[:4000], sys_prompt)
    return {"translated": result["text"], "engine": result["engine"], "target_lang": req.target_lang}


@app.get("/api/briefing")
def api_briefing(lang: str = Query("bi")):
    cache_file = CACHE_DIR / f"briefing_{lang}.json"
    if cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < 10800:
        return json.loads(cache_file.read_text(encoding="utf-8"))

    # Fetch live Open-Meteo 14-day rainfall & temperature for Garissa Town (-0.4532, 39.6461)
    weather_summary = {}
    try:
        url = (
            "https://api.open-meteo.com/v1/forecast?"
            "latitude=-0.4532&longitude=39.6461"
            "&daily=precipitation_sum,temperature_2m_max&forecast_days=14&timezone=Africa%2FNairobi"
        )
        with urllib.request.urlopen(url, timeout=10) as r:
            w = json.loads(r.read().decode("utf-8"))
        daily = w.get("daily", {})
        rain = daily.get("precipitation_sum", [])
        tmax = daily.get("temperature_2m_max", [])
        weather_summary = {
            "total_14d_rain_mm": round(sum(x or 0 for x in rain), 1),
            "peak_day_rain_mm": round(max((x or 0 for x in rain), default=0), 1),
            "max_temp_c": round(max((x or 0 for x in tmax), default=36), 1),
            "dates": daily.get("time", [])[:7],
            "rain_7d": rain[:7],
        }
    except Exception:
        weather_summary = {"total_14d_rain_mm": None, "note": "Live Open-Meteo unreachable"}

    prompt = (
        f"Live 14-day Open-Meteo forecast for Garissa Town: {json.dumps(weather_summary)}. "
        "Write a calm, practical 4-bullet Community Early Warning & Action Briefing (flood/lagha alert level, heat stress guidance, "
        "tree-watering/zai-pit readiness, and River Tana watch). Do not exaggerate."
    )
    sys_p = (
        "You are the Garissa County Early Warning Officer. "
        + ("Provide English + Af-Soomaali." if lang == "bi" else ("Write in Af-Soomaali." if lang == "so" else "Write in English."))
    )
    res = ask_ai(prompt, sys_p)
    out = {"briefing": res["text"], "engine": res["engine"], "weather": weather_summary, "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    cache_file.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


@app.get("/api/gee/summary")
def api_gee_summary():
    """Live Google Earth Engine (garissadrm) Sentinel-2 NDVI & CHIRPS rainfall snapshot."""
    cache_file = CACHE_DIR / "gee_summary.json"
    if cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < 21600:
        return json.loads(cache_file.read_text(encoding="utf-8"))

    try:
        import ee
        ee.Initialize(project=GEE_PROJECT)
        aoi = ee.Geometry.Rectangle([39.6272, -0.4975, 39.7067, -0.3803])
        # Recent 90-day Sentinel-2 SR median NDVI
        end = ee.Date(time.strftime("%Y-%m-%d", time.gmtime()))
        start = end.advance(-90, "day")
        s2 = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(aoi)
            .filterDate(start, end)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
        )
        count = s2.size().getInfo()
        ndvi_mean = None
        if count > 0:
            ndvi = s2.median().normalizedDifference(["B8", "B4"]).rename("NDVI")
            ndvi_mean = ndvi.reduceRegion(ee.Reducer.mean(), aoi, 30, maxPixels=1e7).get("NDVI").getInfo()

        # CHIRPS 30-day rainfall total
        chirps = (
            ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
            .filterBounds(aoi)
            .filterDate(end.advance(-30, "day"), end)
            .sum()
        )
        rain_30d = chirps.reduceRegion(ee.Reducer.mean(), aoi, 5000, maxPixels=1e6).get("precipitation").getInfo()

        out = {
            "status": "live",
            "project": GEE_PROJECT,
            "aoi": "Garissa Urban AOI (91.6 km²)",
            "sentinel2_scenes_90d": count,
            "mean_ndvi_90d": round(float(ndvi_mean), 3) if ndvi_mean is not None else None,
            "chirps_30d_rain_mm": round(float(rain_30d), 1) if rain_30d is not None else None,
            "note": "High NDVI along River Tana (>0.45) must be field-checked for invasive Prosopis juliflora (Mathenge).",
            "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        cache_file.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out
    except Exception as e:
        return {
            "status": "offline-fallback",
            "project": GEE_PROJECT,
            "error": str(e)[:180],
            "note": "Use gee/garissa_nbsos_final_gee.js in Google Earth Engine Code Editor or run earthengine authenticate.",
        }


@app.get("/api/feeds")
def api_feeds():
    cache_file = CACHE_DIR / "feeds.json"
    if cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < 3600:
        return json.loads(cache_file.read_text(encoding="utf-8"))
    items = []
    try:
        with urllib.request.urlopen("https://www.gdacs.org/xml/rss.xml", timeout=8) as r:
            root = ET.fromstring(r.read())
        for it in root.findall(".//item"):
            title = (it.findtext("title") or "").strip()
            if any(k in title.lower() for k in ("kenya", "somalia", "ethiopia", "tana", "flood", "drought")):
                items.append({
                    "source": "GDACS",
                    "title": title,
                    "link": it.findtext("link") or "",
                    "date": it.findtext("pubDate") or "",
                })
            if len(items) >= 8:
                break
    except Exception:
        pass
    out = {"items": items, "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    cache_file.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


@app.get("/api/report/{kind}")
def api_report(kind: str):
    if kind == "analysis":
        p = REPORT_DIR / "Garissa_NBSOS_Final_Data_Analysis_Report.pdf"
    elif kind == "tree-planting":
        p = REPORT_DIR / "Garissa_Town_Tree_Planting_Action_Plan.pdf"
    else:
        raise HTTPException(status_code=404, detail="Unknown report type")
    if not p.exists():
        raise HTTPException(status_code=404, detail="Report PDF not generated yet")
    return FileResponse(path=str(p), media_type="application/pdf", filename=p.name)


@app.get("/qgis/{rest:path}")
@app.get("/mcp_server/{rest:path}")
@app.get("/pipeline/{rest:path}")
def restricted_gis_download(rest: str):
    return JSONResponse(
        status_code=403,
        content={
            "restricted": True,
            "message": "Direct download of the County Government of Garissa QGIS project and internal GIS files is disabled on the public portal. Please email james.mukoma@garissa.go.ke for download access to be enabled.",
            "contact": "james.mukoma@garissa.go.ke",
        },
    )


# Mount static files at root (must be last so /api/* and restricted routes take priority)
app.mount("/", StaticFiles(directory=str(ROOT), html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("NBSOS_PORT", "8000"))
    print(f"Garissa County NBSOS Portal running at http://127.0.0.1:{port}")
    uvicorn.run("server:app", host="127.0.0.1", port=port, reload=False)
