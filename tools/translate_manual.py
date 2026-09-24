#!/usr/bin/env python3
"""Re-translate the English Community Manual (community.html) into Somali and Kiswahili with Gemini and write them back.
   python3 tools/translate_manual.py      (keeps a backup community.html.bak)"""
import re, sys, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); import server
f = ROOT / 'community.html'; html = f.read_text(encoding='utf-8'); shutil.copy(f, str(f) + '.bak')
en = re.search(r'<article data-lang="en"[^>]*>(.*?)</article>', html, re.S).group(1)
for code in ('so', 'sw'):
    tgt = server.LANG_NAME[code]
    m, r = server.gemini([{'role': 'user', 'parts': [{'text': f'Translate this HTML public-information manual for Garissa County communities into natural, correct {tgt}. Keep all HTML tags, numbers, phone numbers, emails and names unchanged. Return only HTML.\n\n' + en}]}], gen_cfg={'temperature': 0.2})
    tr = re.sub(r'^```html?|```$', '', server.text_of(r).strip()).strip()
    html = re.sub(rf'(<article data-lang="{code}"[^>]*>)(.*?)(</article>)', lambda mm: mm.group(1) + '\n' + tr + '\n' + mm.group(3), html, flags=re.S)
    print(code, 'translated with', m)
f.write_text(html, encoding='utf-8'); print('community.html updated (backup: community.html.bak)')
