#!/usr/bin/env python3
"""
Auto-generate / refresh the platform's AI illustrations with your Gemini key.
  python3 tools/generate_images.py            # generate slots that are missing
  python3 tools/generate_images.py --all      # regenerate every slot (e.g. weekly via cron / launchd)
  python3 tools/generate_images.py hero_home  # one slot
Prompts: data/image_prompts.json · Output: assets/generated/<slot>.png + manifest.json (pages swap images automatically)
Key: GEMINI_API_KEY / GOOGLE_API_KEY in NBSOS/.env (or ../.env). Standard library only.
"""
import sys, json, base64
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server  # reuse key loading + model fallback chain
prompts = json.loads((ROOT / 'data' / 'image_prompts.json').read_text())
GEN = ROOT / 'assets' / 'generated'; GEN.mkdir(parents=True, exist_ok=True)
man_p = GEN / 'manifest.json'; man = json.loads(man_p.read_text()) if man_p.exists() else {}
args = [a for a in sys.argv[1:] if not a.startswith('--')]
todo = args or [k for k in prompts if '--all' in sys.argv or k not in man]
if not server.API_KEY: sys.exit('No Gemini key found — add GEMINI_API_KEY=... to NBSOS/.env')
for k in todo:
    p = prompts[k] + '. Style: photorealistic, respectful, locally accurate for Garissa County (Somali pastoralist and riverine communities), 16:9.'
    print(f'→ {k} …', end=' ', flush=True)
    try:
        m, r = server.gemini([{'role': 'user', 'parts': [{'text': p}]}], models=server.IMAGE_MODELS, gen_cfg={'responseModalities': ['TEXT', 'IMAGE']})
        part = next(x for x in r['candidates'][0]['content']['parts'] if 'inlineData' in x)
        ext = 'png' if 'png' in part['inlineData'].get('mimeType', 'png') else 'jpg'
        (GEN / f'{k}.{ext}').write_bytes(base64.b64decode(part['inlineData']['data']))
        man[k] = {'file': f'assets/generated/{k}.{ext}', 'prompt': prompts[k], 'model': m, 'generated': datetime.now(timezone.utc).isoformat()}
        man_p.write_text(json.dumps(man, indent=1)); print('ok', m)
    except Exception as e:
        print('failed:', e)
print('Done. Reload the website to see new images.')
