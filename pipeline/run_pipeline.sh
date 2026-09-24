#!/bin/bash
# Rebuild every NBSOS layer + statistic + atlas map from the raw GARISSADRM files.
# Needs: pip install -r requirements.txt  (geopandas rasterio pysheds shapely pandas openpyxl matplotlib pillow pyproj)
# Inputs: Kenya_SRTM30meters/*.tif.ovr, OUTPUT/hdx_data/FL2023*/FL2024* UNOSAT zips, county/sub-county/schools/health/water files, LUC2010, WorldPop
set -e
cd "$(dirname "$0")"; mkdir -p work/hdx; cd work
G="../../.."   # GARISSADRM
for z in FL20231124KEN_SHP FL20230321KEN_SHP; do mkdir -p hdx/$z; unzip -o -q "$G/OUTPUT/hdx_data/$z.zip.shp" -d hdx/$z; done
mkdir -p hdx/FL2024; unzip -o -q "$G/OUTPUT/hdx_data/FL20240426KEN_SHP.zip.shp" -d hdx/FL2024
for s in 01_dem_prep 02_hydro_tana 03_tana_main 04_hydro_garissa 05_fix_channels 06_build_layers 06b_reclass_tana 07_build_layers2 08_build_layers3 09_build_nbs 10_town_module 11_merge_town 12_build_sevenforks 12b_finalize 13_make_atlas; do
  echo "=== $s"; python3 ../$s.py; done
echo "✅ Pipeline complete — reload http://localhost:8000"
