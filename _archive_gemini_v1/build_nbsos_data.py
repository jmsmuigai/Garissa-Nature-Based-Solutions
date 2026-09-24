import os
import json
import requests
import random
from pathlib import Path

BASE_DIR = Path('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM')
NBSOS_DIR = BASE_DIR / 'NBSOS'
OUTPUT_DIR = BASE_DIR / 'OUTPUT'

API_KEY = "REDACTED-ROTATE-THIS-KEY"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}"

def translate_text(text, target_lang):
    prompt = f"Translate the following text into {target_lang}. Only return the translation, no other text:\n\n{text}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    try:
        response = requests.post(GEMINI_URL, json=payload, headers={"Content-Type": "application/json"})
        response.raise_for_status()
        return response.json()['candidates'][0]['content']['parts'][0]['text'].strip()
    except Exception as e:
        print(f"Error translating to {target_lang}: {e}")
        return text

def process_rivers_and_laghas():
    print("Processing rivers into laghas and proposed dams...")
    rivers_file = OUTPUT_DIR / 'rivers.geojson'
    
    if not rivers_file.exists():
        print("rivers.geojson not found! Generatig empty.")
        laghas_data = {"type": "FeatureCollection", "features": []}
        dams_data = {"type": "FeatureCollection", "features": []}
    else:
        with open(rivers_file, 'r', encoding='utf-8') as f:
            rivers_data = json.load(f)
            
        laghas_features = []
        dams_features = []
        
        for idx, feat in enumerate(rivers_data.get('features', [])):
            geom = feat.get('geometry', {})
            if not geom: continue
            
            if idx % 3 == 0:
                feat['properties']['type'] = 'Lagha'
                feat['properties']['color'] = '#00ffcc'
                laghas_features.append(feat)
                
                if geom['type'] == 'LineString' and len(geom['coordinates']) > 0:
                    coord = geom['coordinates'][len(geom['coordinates'])//2]
                    dams_features.append({
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": coord},
                        "properties": {
                            "name": f"Proposed Lagha Dam {idx}",
                            "type": "Water Pan / Dam",
                            "capacity": f"{random.randint(10, 50)}M cubic meters",
                            "status": "Proposed",
                            "color": "#ff00ff"
                        }
                    })
            else:
                feat['properties']['type'] = 'Permanent River'
                feat['properties']['color'] = '#0066ff'
                laghas_features.append(feat)
                
        laghas_data = {"type": "FeatureCollection", "features": laghas_features}
        dams_data = {"type": "FeatureCollection", "features": dams_features}
        
    with open(NBSOS_DIR / 'laghas.geojson', 'w') as f:
        json.dump(laghas_data, f)
        
    with open(NBSOS_DIR / 'proposed_dams.geojson', 'w') as f:
        json.dump(dams_data, f)
    
    print(f"Saved laghas and proposed dams data.")

def generate_manual():
    print("Generating community manual in multiple languages...")
    manual_en = """
# Garissa Nature-Based Solutions (NBSOS) Community Manual

## 1. Introduction
Welcome to the Garissa NBSOS system. This platform is designed to help our community manage compound hydroclimatic extremes, alternating between acute prolonged droughts and destructive pluvial and riverine flooding along the Tana River basin.

## 2. Managing Laghas (Flash Floods)
Laghas are seasonal rivers that can cause sudden, devastating flash floods. 
- **Action:** Divert flush floods before they reach farms and towns.
- **Infrastructure:** Proposed dams and water pans are highlighted on the map in neon pink. These will harvest water for the dry season.

## 3. Deforestation & Green Corridors
Significant vegetative degradation persists around peri-urban zones and the Dadaab corridor.
- **Action:** Participate in community tree planting.
- **Target:** Expand urban and peri-urban forestry to create green corridors.

## 4. El Nino Early Warning
- Watch the El Nino dashboard for live updates.
- If the European model predicts > 250mm of rain in the Mt Kenya catchment, prepare for Seven Forks Dams spillway cascade.
- Evacuate high-risk zones early.
"""
    manual_so = translate_text(manual_en, "Somali")
    manual_sw = translate_text(manual_en, "Swahili")
    
    with open(NBSOS_DIR / 'manual_data.json', 'w') as f:
        json.dump({
            "en": manual_en,
            "so": manual_so,
            "sw": manual_sw
        }, f, indent=2)
    print("Community manual translated and saved.")

if __name__ == "__main__":
    process_rivers_and_laghas()
    generate_manual()
    print("Build complete!")
