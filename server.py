#!/usr/bin/env python3
"""
Garissa NBSOS — local web server + secure AI gateway
=====================================================
Serves the NBSOS website on http://localhost:8000 and proxies all Gemini calls
so the API key NEVER reaches the browser.

Run:   python3 server.py            (or double-click Start_NBSOS.command on macOS)
Key:   read from env GEMINI_API_KEY / GOOGLE_API_KEY, or from NBSOS/.env or ../.env
Only the Python standard library is used - no installs needed.

Endpoints
  GET  /api/status                 -> is AI configured? which model?
  POST /api/chat       {messages, lang}          -> multilingual assistant (EN / SO / SW)
  POST /api/translate  {text, target}            -> Gemini translation (Somali / Kiswahili)
  GET  /api/briefing?lang=en|so|sw               -> AI early-warning briefing from live ECMWF/GFS data (cached 3 h)
  POST /api/generate-image {key, prompt}         -> Gemini image generation -> assets/generated/<key>.png
  GET  /api/feeds                                -> curated + live humanitarian feeds (ReliefWeb, GDACS) (cached 1 h)
"""
import json, os, re, sys, time, base64, threading, webbrowser, urllib.request, urllib.parse, ssl
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("NBSOS_PORT", "8000"))
CACHE = ROOT / "data" / "cache"; CACHE.mkdir(parents=True, exist_ok=True)
GEN = ROOT / "assets" / "generated"; GEN.mkdir(parents=True, exist_ok=True)
TEXT_MODELS = [m for m in [os.environ.get("GEMINI_MODEL"), "gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash", "gemini-2.5-pro"] if m]
IMAGE_MODELS = [m for m in [os.environ.get("GEMINI_IMAGE_MODEL"), "gemini-2.5-flash-image", "gemini-2.5-flash-image-preview", "gemini-2.0-flash-preview-image-generation"] if m]
LANG_NAME = {"en": "English", "so": "Somali (Af-Soomaali)", "sw": "Kiswahili"}

def load_key():
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(k): return os.environ[k].strip()
    for p in (ROOT / ".env", ROOT.parent / ".env"):
        if p.exists():
            for line in p.read_text(errors="ignore").splitlines():
                m = re.match(r"\s*(GEMINI_API_KEY|GOOGLE_API_KEY)\s*=\s*['\"]?([^'\"\s]+)", line)
                if m: return m.group(2)
    return None
API_KEY = load_key()

def http_json(url, payload=None, timeout=60, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "Garissa-NBSOS/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
        return json.loads(r.read().decode())

def gemini(contents, system=None, models=None, gen_cfg=None):
    if not API_KEY: raise RuntimeError("No Gemini API key found. Add GEMINI_API_KEY=... to NBSOS/.env")
    last = None
    for m in (models or TEXT_MODELS):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={API_KEY}"
        body = {"contents": contents}
        if system: body["systemInstruction"] = {"parts": [{"text": system}]}
        if gen_cfg: body["generationConfig"] = gen_cfg
        try:
            return m, http_json(url, body, timeout=90)
        except Exception as e:
            last = e; continue
    raise RuntimeError(f"Gemini request failed on all models: {last}")

def text_of(resp):
    try: return "".join(p.get("text", "") for p in resp["candidates"][0]["content"]["parts"])
    except Exception: return ""

def knowledge():
    """System prompt grounded in the project's own computed statistics + knowledge base."""
    kb = (ROOT / "data" / "knowledge_base.md").read_text(encoding="utf-8") if (ROOT / "data" / "knowledge_base.md").exists() else ""
    st = (ROOT / "data" / "stats.json").read_text(encoding="utf-8") if (ROOT / "data" / "stats.json").exists() else "{}"
    return ("You are 'Garissa NBSOS Assistant' (Msaidizi / Kaaliye), the multilingual AI helper of the Garissa County "
            "Nature-Based Solutions Opportunity Scan platform (County Government of Garissa with World Bank GFDRR, "
            "University of Turku, ESA, UNEP, NDMA and Kenya Red Cross). Audience: residents, farmers, pastoralists, "
            "county officers and partners. Rules: (1) Be factual; use ONLY the facts below or clearly general knowledge; "
            "say when you are unsure. (2) Reply in the SAME language as the user (English, Somali or Kiswahili); if the "
            "user selected a language, use it. Use simple words for community members. (3) For life-safety questions give "
            "clear actions and remind people to follow NDMA, KMD, Kenya Red Cross and County Disaster Management "
            "instructions (Kenya Red Cross toll-free 1199). (4) Keep answers under 180 words unless asked for detail; use "
            "short bullet points. (5) Never invent statistics.\n\n=== PROJECT STATISTICS (computed) ===\n" + st[:12000] +
            "\n\n=== KNOWLEDGE BASE ===\n" + kb[:20000])

def open_meteo_snapshot():
    pts = {"Garissa Town": (-0.4536, 39.646), "Mt Kenya": (-0.25, 37.55), "Aberdares": (-0.6, 36.7), "Dadaab": (0.06, 40.31)}
    out = {}
    for n, (la, lo) in pts.items():
        u = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&daily=precipitation_sum,precipitation_probability_max"
             "&models=ecmwf_ifs025,gfs_seamless&forecast_days=14&timezone=Africa%%2FNairobi" % (la, lo))
        try:
            d = http_json(u, timeout=30)["daily"]
            e = [x or 0 for x in d.get("precipitation_sum_ecmwf_ifs025", [])]; g = [x or 0 for x in d.get("precipitation_sum_gfs_seamless", [])]
            out[n] = {"dates": d["time"], "ecmwf_mm": e, "gfs_mm": g, "ecmwf_7d": round(sum(e[:7]), 1), "gfs_7d": round(sum(g[:7]), 1),
                      "ecmwf_14d": round(sum(e), 1), "gfs_14d": round(sum(g), 1)}
        except Exception as ex:
            out[n] = {"error": str(ex)}
    return out

def cached(name, ttl, fn):
    p = CACHE / name
    if p.exists() and time.time() - p.stat().st_mtime < ttl:
        return json.loads(p.read_text())
    v = fn()
    if v.get('ok', True): p.write_text(json.dumps(v))
    return v

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(ROOT), **k)
    def log_message(self, fmt, *args):
        if args and "/api/" in str(args[0]): sys.stderr.write("[api] " + (fmt % args) + "\n")
    def end_headers(self):
        self.send_header("Cache-Control", "no-cache"); super().end_headers()
    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        return json.loads(self.rfile.read(n).decode() or "{}") if n else {}
    def do_GET(self):
        path = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(path.query)
        if path.path == "/": self.path = "/index.html"
        if path.path == "/api/status":
            return self._json({"ai": bool(API_KEY), "text_models": TEXT_MODELS, "image_models": IMAGE_MODELS, "time": datetime.now(timezone.utc).isoformat()})
        if path.path == "/api/briefing":
            lang = (q.get("lang", ["en"])[0])[:2]
            try:
                def mk():
                    snap = open_meteo_snapshot()
                    prompt = ("Using this live 14-day forecast (mm/day) from the European ECMWF IFS and American GFS models, write a short "
                              f"early-warning briefing for Garissa County in {LANG_NAME.get(lang,'English')}. Include: 1) expected rain in Garissa "
                              "(next 7 and 14 days, where models agree/disagree), 2) upper Tana catchment (Mt Kenya/Aberdares) rain and what it "
                              "means for Seven Forks dam spill risk and river flooding at Garissa 2.5-5 days later, 3) flash-flood risk on laghas, "
                              "4) three concrete community actions. Max 170 words, plain language, headings in bold.\n\nDATA:\n" + json.dumps(snap))
                    m, r = gemini([{"role": "user", "parts": [{"text": prompt}]}], system=knowledge())
                    return {"model": m, "lang": lang, "generated": datetime.now(timezone.utc).isoformat(), "text": text_of(r), "data": snap}
                return self._json(cached(f"briefing_{lang}.json", 3 * 3600, mk))
            except Exception as e:
                return self._json({"error": str(e)}, 503)
        if path.path == "/api/feeds":
            def mk():
                items = []
                try:
                    u = ("https://api.reliefweb.int/v1/reports?appname=garissa-county-nbsos&limit=12&sort[]=date:desc"
                         "&query[value]=Garissa%20OR%20%22Tana%20River%22%20flood&fields[include][]=title&fields[include][]=url"
                         "&fields[include][]=date.created&fields[include][]=source.shortname")
                    for d in http_json(u, timeout=25).get("data", []):
                        f = d.get("fields", {})
                        items.append({"source": "ReliefWeb · " + ", ".join(s.get("shortname", "") for s in f.get("source", [])[:2]),
                                      "title": f.get("title"), "url": f.get("url"), "date": f.get("date", {}).get("created", "")[:10]})
                except Exception as e:
                    items.append({"source": "ReliefWeb", "title": f"Live feed unavailable ({e.__class__.__name__}) – showing curated items", "url": "https://reliefweb.int/country/ken", "date": ""})
                try:
                    req = urllib.request.Request("https://www.gdacs.org/xml/rss.xml", headers={"User-Agent": "Garissa-NBSOS/1.0"})
                    xml = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
                    for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
                        t = re.search(r"<title>(.*?)</title>", it, re.S); l = re.search(r"<link>(.*?)</link>", it, re.S); d = re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)
                        if t and re.search(r"Kenya|Somalia|Ethiopia", t.group(1)):
                            items.append({"source": "GDACS", "title": re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1)), "url": l.group(1) if l else "https://www.gdacs.org", "date": d.group(1)[:16] if d else ""})
                except Exception:
                    pass
                ok = any(i.get("url") and "unavailable" not in i.get("title", "") for i in items)
                return {"generated": datetime.now(timezone.utc).isoformat(), "items": items, "ok": ok}
            return self._json(cached("feeds.json", 3600, mk))
        return super().do_GET()
    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            b = self._body()
            if path == "/api/chat":
                msgs = b.get("messages", [])[-12:]; lang = b.get("lang", "auto")
                contents = [{"role": "model" if m.get("role") in ("assistant", "model") else "user", "parts": [{"text": str(m.get("content", ""))[:4000]}]} for m in msgs]
                sys_p = knowledge() + (f"\n\nThe user selected language: {LANG_NAME.get(lang)}. Reply in it." if lang in LANG_NAME else "")
                m, r = gemini(contents, system=sys_p, gen_cfg={"temperature": 0.4, "maxOutputTokens": 900})
                return self._json({"model": m, "reply": text_of(r)})
            if path == "/api/translate":
                tgt = LANG_NAME.get(b.get("target", "so"), b.get("target", "Somali"))
                prompt = (f"Translate the following public-information text for Garissa County communities into natural, correct {tgt}. "
                          "Keep Markdown/HTML tags, numbers, place names and organisation names unchanged. Return ONLY the translation.\n\n" + str(b.get("text", ""))[:20000])
                m, r = gemini([{"role": "user", "parts": [{"text": prompt}]}], gen_cfg={"temperature": 0.2})
                return self._json({"model": m, "translation": text_of(r)})
            if path == "/api/generate-image":
                key = re.sub(r"[^a-z0-9_\-]", "", str(b.get("key", "image")).lower())[:60] or "image"
                prompt = str(b.get("prompt", ""))[:2000]
                m, r = gemini([{"role": "user", "parts": [{"text": prompt}]}], models=IMAGE_MODELS, gen_cfg={"responseModalities": ["TEXT", "IMAGE"]})
                for p in r["candidates"][0]["content"]["parts"]:
                    if "inlineData" in p:
                        raw = base64.b64decode(p["inlineData"]["data"]); ext = "png" if "png" in p["inlineData"].get("mimeType", "png") else "jpg"
                        (GEN / f"{key}.{ext}").write_bytes(raw)
                        man = GEN / "manifest.json"; mf = json.loads(man.read_text()) if man.exists() else {}
                        mf[key] = {"file": f"assets/generated/{key}.{ext}", "prompt": prompt, "model": m, "generated": datetime.now(timezone.utc).isoformat()}
                        man.write_text(json.dumps(mf, indent=1))
                        return self._json({"ok": True, "file": mf[key]["file"], "model": m})
                return self._json({"ok": False, "error": "Model returned no image", "text": text_of(r)}, 502)
            return self._json({"error": "unknown endpoint"}, 404)
        except Exception as e:
            return self._json({"error": str(e)}, 503)

if __name__ == "__main__":
    print("=" * 64)
    print(" Garissa NBSOS platform  ->  http://localhost:%d" % PORT)
    print(" AI gateway: %s" % ("ON (key loaded, model chain: %s)" % ", ".join(TEXT_MODELS) if API_KEY else "OFF - add GEMINI_API_KEY to NBSOS/.env"))
    print(" Press Ctrl+C to stop.")
    print("=" * 64)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    if "--no-browser" not in sys.argv:
        threading.Timer(1.2, lambda: webbrowser.open(f"http://localhost:{PORT}/index.html")).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\nStopped.")
