"""
===============================================================================
County Government of Garissa — Final NBSOS Complete QGIS Python Console Loader
Directorate of ICT and GIS (james.mukoma@garissa.go.ke)
===============================================================================
HOW TO USE IN QGIS 3.28+ (macOS / Windows / Linux):
  1. Open QGIS -> Plugins -> Python Console -> Show Editor
  2. Open this file (garissa_nbsos_qgis.py) and click Run Script (green play)
     OR paste: exec(open('/Users/james/CURRENT PROJECTS/GNBS/Garissa_Final_Deliveries/portal_repo/qgis/garissa_nbsos_qgis.py').read())
  3. All Final Urban & Catchment layers load with their official .qml styles,
     repaired EPSG:32737 CRS for Buildings/Waterways, County Infrastructure
     (Schools, Hospitals, Boreholes, Water Pans), and Top 12 Tree-Planting Zones!
===============================================================================
"""

import os
from pathlib import Path
from qgis.core import (
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
    QgsCoordinateReferenceSystem,
    QgsSymbol,
    QgsSimpleMarkerSymbolLayer,
    QgsSimpleFillSymbolLayer,
    QgsSingleSymbolRenderer,
)
from PyQt5.QtGui import QColor

# --- CONFIGURATION (Adjust if you move folders) ---
BASE_DELIVERY = Path("/Users/james/CURRENT PROJECTS/GNBS/Garissa_Final_Deliveries")
REPO_DATA = BASE_DELIVERY / "portal_repo" / "data"
URBAN_DIR = BASE_DELIVERY / "_extracted" / "Garissa_Urban_Export"
CATCHMENT_DIR = BASE_DELIVERY / "_extracted" / "Garissa_Catchment_Export"
INCLUDE_1GB_CATCHMENT_RASTERS = False  # Set True if you also want 1.1GB Catchment Buildings.tif & Waterways.tif

project = QgsProject.instance()
project.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
root = project.layerTreeRoot()


def get_or_create_group(name, checked=True):
    grp = root.findGroup(name)
    if grp is None:
        grp = root.addGroup(name)
    grp.setItemVisibilityChecked(checked)
    return grp


def add_vector(path: Path, name: str, group, color_hex="#1E5631", size=3.0, qml_path: Path = None, fix_crs=None, visible=True):
    if not path.exists():
        print(f"[SKIP] Missing vector: {path}")
        return None
    lyr = QgsVectorLayer(str(path), name, "ogr")
    if not lyr.isValid():
        print(f"[WARN] Invalid vector: {path}")
        return None
    if fix_crs and not lyr.crs().isValid():
        lyr.setCrs(QgsCoordinateReferenceSystem(fix_crs))
    if qml_path and qml_path.exists():
        lyr.loadNamedStyle(str(qml_path))
    else:
        sym = QgsSymbol.defaultSymbol(lyr.geometryType())
        if sym:
            sym.setColor(QColor(color_hex))
            if lyr.geometryType() == 0:  # Point
                sym.setSize(size)
            elif lyr.geometryType() == 2:  # Polygon
                sym.setOpacity(0.42)
            lyr.setRenderer(QgsSingleSymbolRenderer(sym))
    project.addMapLayer(lyr, False)
    node = group.addLayer(lyr)
    node.setItemVisibilityChecked(visible)
    return lyr


def add_raster(tif_path: Path, name: str, group, qml_path: Path = None, visible=False):
    if not tif_path.exists():
        print(f"[SKIP] Missing raster: {tif_path}")
        return None
    lyr = QgsRasterLayer(str(tif_path), name)
    if not lyr.isValid():
        print(f"[WARN] Invalid raster: {tif_path}")
        return None
    if qml_path and qml_path.exists():
        lyr.loadNamedStyle(str(qml_path))
    project.addMapLayer(lyr, False)
    node = group.addLayer(lyr)
    node.setItemVisibilityChecked(visible)
    return lyr


print("Loading County Government of Garissa — Final NBSOS Workspace...")

# 1. Tree-Planting & Ground-Truthing Group
g_tree = get_or_create_group("1. Tree-Planting & Ground-Truthing (Garissa ICT & GIS)", True)
add_vector(REPO_DATA / "tree_planting_zones.geojson", "Top 12 Tree-Planting Priority Zones (90.9 ha)", g_tree, "#1E5631", visible=True)
add_vector(REPO_DATA / "urban_institutions_enriched.geojson", "Urban Schools, Clinics & Boreholes (Enriched)", g_tree, "#C99738", size=3.4, visible=True)

# 2. County Infrastructure Checkboxes
g_infra = get_or_create_group("2. County Infrastructure (Schools, Health, Boreholes)", True)
add_vector(REPO_DATA / "schools.geojson", "Schools (267)", g_infra, "#D97706", size=2.8, visible=True)
add_vector(REPO_DATA / "health_facilities.geojson", "Hospitals & Health Facilities (87)", g_infra, "#DC2626", size=3.2, visible=True)
add_vector(REPO_DATA / "boreholes.geojson", "Boreholes (190)", g_infra, "#0284C7", size=2.8, visible=True)
add_vector(REPO_DATA / "water_pans.geojson", "Water Pans (322)", g_infra, "#0891B2", size=2.4, visible=False)
add_vector(REPO_DATA / "towns.geojson", "Towns & Centres (11)", g_infra, "#7C3AED", size=4.0, visible=True)
add_vector(REPO_DATA / "refugee_camps.geojson", "Refugee Camps (4)", g_infra, "#EA580C", visible=False)
add_vector(REPO_DATA / "subcounties.geojson", "Garissa Sub-Counties (7)", g_infra, "#C99738", visible=False)

# 3. Repaired Urban Vectors & Floodplain
g_urb_vec = get_or_create_group("3. Final Urban Boundaries, Waterways & Buildings (CRS Fixed)", True)
add_vector(URBAN_DIR / "Urban scale.shp", "Garissa Urban AOI (91.6 km2)", g_urb_vec, "#8C2D0D", qml_path=URBAN_DIR / "Urban scale.qml", visible=True)
add_vector(URBAN_DIR / "Flood extent.shp", "1,500-yr Fluvial Flood Extent", g_urb_vec, "#62A6FB", qml_path=URBAN_DIR / "Flood extent.qml", visible=True)
add_vector(URBAN_DIR / "Waterways.shp", "Urban Waterways (EPSG:32737 Fixed)", g_urb_vec, "#0E9AA7", qml_path=URBAN_DIR / "Waterways.qml", fix_crs="EPSG:32737", visible=True)
add_vector(URBAN_DIR / "Buildings.shp", "Urban Buildings (6,769 - EPSG:32737 Fixed)", g_urb_vec, "#475569", qml_path=URBAN_DIR / "Buildings.qml", fix_crs="EPSG:32737", visible=False)

# 4. Final Urban MCA Scenarios (Official QML Styles)
g_mca = get_or_create_group("4. Final Urban MCA Scenarios (10m)", True)
for stem, vis in [
    ("Equal weight scenario", True),
    ("Flooding reduction heavy weight scenario", False),
    ("Urban heat stress mitigation heavy weight scenario", False),
    ("Biodiversity enhancement heavy weight scenario", False),
    ("Erosion Mitigation Heavy Weight Scenario", False),
    ("Health and recreation enhancement heavy weight scenario", False),
]:
    add_raster(URBAN_DIR / f"{stem}.tif", stem, g_mca, URBAN_DIR / f"{stem}.qml", visible=vis)

# 5. Final Urban Hazard Priorities & Protection/Creation
g_prio = get_or_create_group("5. Final Urban Priorities, Protection & Floodplain", False)
for stem in [
    "Urban heat stress priority",
    "Flooding priority",
    "Flooding exposure",
    "Erosion Priority",
    "Health and recreation priority",
    "NBS protection opportunities",
    "NBS Creation Opportunities",
    "River Floodplain Protection Opportunities",
    "River Floodplain Creation Opportunities",
    "Land cover",
]:
    add_raster(URBAN_DIR / f"{stem}.tif", stem, g_prio, URBAN_DIR / f"{stem}.qml", visible=False)

# 6. Catchment Scale Layers (9,822 km2)
g_cat = get_or_create_group("6. Catchment Scale Assessment (9,822 km2)", False)
add_vector(CATCHMENT_DIR / "Catchment scale.shp", "Catchment AOI Boundary", g_cat, "#1E5631", qml_path=CATCHMENT_DIR / "Catchment scale.qml", visible=True)
add_vector(REPO_DATA / "laghas_classified.geojson", "Classified County Laghas (1,540)", g_cat, "#0284C7", visible=False)
add_vector(REPO_DATA / "seven_forks_dams.geojson", "Seven Forks Upstream Dams", g_cat, "#7B2CBF", size=4.2, visible=False)
for stem in [
    "Flooding exposure",
    "Flooding priority",
    "NBS protection opportunities",
    "NBS Creation Opportunities",
    "NBS Creation Opportunities for River & Stream Renaturation",
    "NBS Creation Opportunities for Open Green Spaces",
    "NBS Creation Opportunities for Bioretention Area",
]:
    add_raster(CATCHMENT_DIR / f"{stem}.tif", f"Catchment - {stem}", g_cat, CATCHMENT_DIR / f"{stem}.qml", visible=False)

if INCLUDE_1GB_CATCHMENT_RASTERS:
    for stem in ("Buildings", "Waterways"):
        add_raster(CATCHMENT_DIR / f"{stem}.tif", f"Catchment - {stem}", g_cat, CATCHMENT_DIR / f"{stem}.qml", visible=False)

# 7. Satellite & OSM Basemaps
g_base = get_or_create_group("7. Basemaps", True)
esri_uri = "type=xyz&url=https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}&zmax=19&zmin=0"
osm_uri = "type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0"
esri_lyr = QgsRasterLayer(esri_uri, "Esri World Imagery", "wms")
osm_lyr = QgsRasterLayer(osm_uri, "OpenStreetMap", "wms")
if esri_lyr.isValid():
    project.addMapLayer(esri_lyr, False)
    g_base.addLayer(esri_lyr).setItemVisibilityChecked(True)
if osm_lyr.isValid():
    project.addMapLayer(osm_lyr, False)
    g_base.addLayer(osm_lyr).setItemVisibilityChecked(False)

# Zoom to Garissa Town Urban AOI
try:
    from qgis.utils import iface
    urb_lyrs = project.mapLayersByName("Garissa Urban AOI (91.6 km2)")
    if urb_lyrs and iface:
        iface.mapCanvas().setExtent(urb_lyrs[0].extent())
        iface.mapCanvas().refresh()
except Exception:
    pass

print("✅ Garissa County Final NBSOS QGIS Workspace loaded successfully!")
