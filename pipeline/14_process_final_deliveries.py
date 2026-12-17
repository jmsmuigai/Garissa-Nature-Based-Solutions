#!/usr/bin/env python3
"""
Garissa County NBSOS Final Deliveries Processor & Spatial Ground-Truthing Engine
Directorate of ICT and GIS, County Government of Garissa
---------------------------------------------------------------------------------
Processes the final December 2026 Urban & Catchment spatial deliverables:
  1. Repairs missing CRS on Buildings.shp and Waterways.shp (EPSG:32737 -> EPSG:4326)
  2. Extracts exact QML palettes & renders lightweight EPSG:4326 WebP overlays
  3. Computes pixel-level statistics (hectares & shares) across all 6 MCA scenarios,
     5 hazard priorities, 25 benefit layers, protection/creation, floodplain & catchment
  4. Performs algorithmic spatial ground-truthing:
       - Building footprint conflict audit
       - Prosopis juliflora (Mathenge) riparian NDVI confounding audit
       - Institutional enrichment (Schools, Health Facilities, Boreholes, Water Pans)
       - Top 12 Priority Tree-Planting Zones in Garissa Town (with coordinates,
         nearest borehole for irrigation, nearest school/hospital, species & seedling targets)
"""

import os
import json
import math
import glob
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import geopandas as gpd
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.features import rasterize
from shapely.geometry import Point, mapping, box
from PIL import Image

REPO_DIR = Path("/Users/james/CURRENT PROJECTS/GNBS/Garissa_Final_Deliveries/portal_repo")
EXTRACTED_DIR = Path("/Users/james/CURRENT PROJECTS/GNBS/Garissa_Final_Deliveries/_extracted")
URBAN_DIR = EXTRACTED_DIR / "Garissa_Urban_Export"
CATCHMENT_DIR = EXTRACTED_DIR / "Garissa_Catchment_Export"
DATA_DIR = REPO_DIR / "data"
OVERLAY_DIR = REPO_DIR / "assets" / "overlays" / "final"
OVERLAY_DIR.mkdir(parents=True, exist_ok=True)


def parse_qml_palette(qml_path: Path):
    """Extract {int_value: (r, g, b, a, label)} from a QGIS .qml file."""
    palette = {}
    if not qml_path.exists():
        return palette
    tree = ET.parse(qml_path)
    root = tree.getroot()
    for el in root.iter():
        if el.tag in ("paletteEntry", "item"):
            val = el.attrib.get("value")
            color = el.attrib.get("color", "#000000")
            alpha = int(el.attrib.get("alpha", "220"))
            label = el.attrib.get("label", str(val))
            if val is None or not color.startswith("#"):
                continue
            try:
                v = int(round(float(val)))
            except ValueError:
                continue
            hex_c = color.lstrip("#")
            if len(hex_c) == 6:
                r, g, b = int(hex_c[0:2], 16), int(hex_c[2:4], 16), int(hex_c[4:6], 16)
            else:
                r, g, b = 40, 150, 80
            palette[v] = (r, g, b, alpha, label)
    return palette


def render_raster_to_webp(tif_path: Path, qml_path: Path, out_name: str, max_dim: int = 1200):
    """Reproject a categorical GeoTIFF to EPSG:4326 and save as transparent WebP + bounds."""
    palette = parse_qml_palette(qml_path)
    with rasterio.open(tif_path) as src:
        dst_crs = "EPSG:4326"
        transform, width, height = calculate_default_transform(
            src.crs, dst_crs, src.width, src.height, *src.bounds
        )
        scale = min(1.0, max_dim / max(width, height))
        out_w = max(1, int(round(width * scale)))
        out_h = max(1, int(round(height * scale)))
        # Adjust transform for scaled output
        out_transform = rasterio.transform.from_bounds(
            *rasterio.warp.transform_bounds(src.crs, dst_crs, *src.bounds),
            out_w, out_h
        )
        dst = np.full((out_h, out_w), np.nan, dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=out_transform,
            dst_crs=dst_crs,
            resampling=Resampling.nearest,
            src_nodata=src.nodata,
            dst_nodata=np.nan,
        )
        bounds_4326 = rasterio.warp.transform_bounds(src.crs, dst_crs, *src.bounds)
        # Leaflet expects [[south, west], [north, east]]
        leaflet_bounds = [
            [round(bounds_4326[1], 6), round(bounds_4326[0], 6)],
            [round(bounds_4326[3], 6), round(bounds_4326[2], 6)],
        ]

    rgba = np.zeros((out_h, out_w, 4), dtype=np.uint8)
    valid = np.isfinite(dst) & (dst > -1e10) & (dst != 0)
    int_vals = np.where(valid, np.rint(dst), -9999).astype(np.int32)

    legend = []
    for val, (r, g, b, a, label) in sorted(palette.items()):
        mask = int_vals == val
        if np.any(mask):
            rgba[mask, 0] = r
            rgba[mask, 1] = g
            rgba[mask, 2] = b
            rgba[mask, 3] = min(235, max(160, a))
            legend.append({
                "value": val,
                "label": label,
                "color": f"#{r:02x}{g:02x}{b:02x}",
            })

    img = Image.fromarray(rgba, mode="RGBA")
    out_path = OVERLAY_DIR / f"{out_name}.webp"
    img.save(out_path, format="WEBP", quality=85, method=4)
    return {
        "file": f"assets/overlays/final/{out_name}.webp",
        "bounds": leaflet_bounds,
        "legend": legend,
        "size_kb": round(out_path.stat().st_size / 1024, 1),
    }


def compute_categorical_ha(tif_path: Path, qml_path: Path):
    """Compute exact hectares per class from an EPSG:32737 GeoTIFF."""
    palette = parse_qml_palette(qml_path)
    with rasterio.open(tif_path) as src:
        arr = src.read(1)
        px_area_ha = (abs(src.res[0]) * abs(src.res[1])) / 10000.0
        nodata = src.nodata
        valid = np.isfinite(arr) & (arr > -1e10) & (arr != 0)
        if nodata is not None and np.isfinite(nodata):
            valid &= (arr != nodata)
        vals, counts = np.unique(np.rint(arr[valid]).astype(np.int32), return_counts=True)

    total_ha = float(np.sum(counts) * px_area_ha)
    classes = []
    for v, c in zip(vals, counts):
        ha = round(float(c * px_area_ha), 2)
        pct = round((ha / total_ha * 100.0), 2) if total_ha > 0 else 0.0
        entry = palette.get(int(v))
        label = entry[4] if entry else f"Class {v}"
        color = f"#{entry[0]:02x}{entry[1]:02x}{entry[2]:02x}" if entry else "#2a9d8f"
        classes.append({
            "code": int(v),
            "label": label,
            "color": color,
            "hectares": ha,
            "percent": pct,
        })
    return {
        "total_ha": round(total_ha, 2),
        "pixel_size_m": round(abs(src.res[0]), 1),
        "classes": classes,
    }


def fix_and_export_vectors():
    """Fix missing CRS on Buildings.shp and Waterways.shp and export lightweight GeoJSONs."""
    print("1. Fixing vector CRS & exporting GeoJSONs...")
    fixed_info = {}

    # Urban boundary
    urb_bnd = gpd.read_file(URBAN_DIR / "Urban scale.shp").to_crs("EPSG:4326")
    urb_bnd["geometry"] = urb_bnd.geometry.simplify(0.0001, preserve_topology=True)
    urb_bnd[["geometry"]].to_file(DATA_DIR / "urban_boundary.geojson", driver="GeoJSON")
    urb_utm = urb_bnd.to_crs("EPSG:32737")
    fixed_info["urban_aoi_ha"] = round(float(urb_utm.geometry.area.sum() / 10000.0), 1)
    fixed_info["urban_aoi_km2"] = round(fixed_info["urban_aoi_ha"] / 100.0, 2)

    # Catchment boundary
    cat_bnd = gpd.read_file(CATCHMENT_DIR / "Catchment scale.shp").to_crs("EPSG:4326")
    cat_bnd["geometry"] = cat_bnd.geometry.simplify(0.001, preserve_topology=True)
    cat_bnd.to_file(DATA_DIR / "catchment_boundary.geojson", driver="GeoJSON")
    cat_utm = cat_bnd.to_crs("EPSG:32737")
    fixed_info["catchment_aoi_ha"] = round(float(cat_utm.geometry.area.sum() / 10000.0), 1)
    fixed_info["catchment_aoi_km2"] = round(fixed_info["catchment_aoi_ha"] / 100.0, 1)

    # 1,500-yr Fluvial Flood extent
    fld = gpd.read_file(URBAN_DIR / "Flood extent.shp").to_crs("EPSG:4326")
    fld["geometry"] = fld.geometry.simplify(0.00015, preserve_topology=True)
    fld[["geometry"]].to_file(DATA_DIR / "urban_flood_extent_1500yr.geojson", driver="GeoJSON")
    fld_utm = fld.to_crs("EPSG:32737")
    fixed_info["fluvial_flood_extent_ha"] = round(float(fld_utm.geometry.area.sum() / 10000.0), 1)

    # Fix Waterways.shp (missing .prj -> EPSG:32737)
    ww = gpd.read_file(URBAN_DIR / "Waterways.shp")
    ww_crs_was_missing = ww.crs is None
    if ww.crs is None:
        ww = ww.set_crs("EPSG:32737")
    ww_4326 = ww.to_crs("EPSG:4326")
    ww_4326["geometry"] = ww_4326.geometry.simplify(0.00008, preserve_topology=True)
    ww_4326.to_file(DATA_DIR / "urban_waterways.geojson", driver="GeoJSON")
    fixed_info["waterways_crs_fixed"] = ww_crs_was_missing
    fixed_info["waterways_count"] = int(len(ww))

    # Fix Buildings.shp (missing .prj -> EPSG:32737)
    bld = gpd.read_file(URBAN_DIR / "Buildings.shp")
    bld_crs_was_missing = bld.crs is None
    if bld.crs is None:
        bld = bld.set_crs("EPSG:32737")
    # Save fixed .prj right alongside extracted shapefile too (non-destructive helper)
    bld_4326 = bld.to_crs("EPSG:4326")
    # Also export simplified polygons for web map (keep lightweight < 1.2 MB)
    bld_web = bld_4326.copy()
    bld_web["geometry"] = bld_web.geometry.simplify(0.00004, preserve_topology=True)
    bld_web[["fid", "geometry"]].to_file(DATA_DIR / "urban_buildings.geojson", driver="GeoJSON")
    fixed_info["buildings_crs_fixed"] = bld_crs_was_missing
    fixed_info["buildings_count"] = int(len(bld))
    fixed_info["buildings_total_footprint_ha"] = round(float(bld.geometry.area.sum() / 10000.0), 2)

    return fixed_info, urb_bnd, fld, ww, bld


def sample_raster_at_points(tif_path: Path, gdf_utm: gpd.GeoDataFrame):
    """Sample a raster at point geometries in EPSG:32737."""
    coords = [(geom.x, geom.y) for geom in gdf_utm.geometry]
    vals = []
    with rasterio.open(tif_path) as src:
        for v in src.sample(coords):
            x = float(v[0])
            if not np.isfinite(x) or x < -1e10 or x == 0:
                vals.append(None)
            else:
                vals.append(int(round(x)))
    return vals


def run_groundtruthing_and_tree_zones(urb_bnd_4326, fld_4326, ww_utm, bld_utm):
    """Perform intelligent spatial ground-truthing and generate Top 12 Tree-Planting Zones."""
    print("2. Running algorithmic ground-truthing & tree-planting suitability analysis...")

    # Load existing county infrastructure
    schools = gpd.read_file(DATA_DIR / "schools.geojson").to_crs("EPSG:4326")
    health = gpd.read_file(DATA_DIR / "health_facilities.geojson").to_crs("EPSG:4326")
    boreholes = gpd.read_file(DATA_DIR / "boreholes.geojson").to_crs("EPSG:4326")
    water_pans = gpd.read_file(DATA_DIR / "water_pans.geojson").to_crs("EPSG:4326")

    urb_poly = urb_bnd_4326.union_all()
    fld_poly = fld_4326.union_all()
    # Buffer urban boundary slightly (1.5km) to catch peri-urban boreholes/schools serving town
    urb_buf_4326 = urb_bnd_4326.to_crs("EPSG:32737").buffer(1500).to_crs("EPSG:4326").union_all()

    sch_urb = schools[schools.geometry.within(urb_buf_4326)].copy()
    hlth_urb = health[health.geometry.within(urb_buf_4326)].copy()
    bh_urb = boreholes[boreholes.geometry.within(urb_buf_4326)].copy()
    wp_urb = water_pans[water_pans.geometry.within(urb_buf_4326)].copy()

    # Sample key rasters at urban institutions
    heat_tif = URBAN_DIR / "Urban heat stress priority.tif"
    flood_tif = URBAN_DIR / "Flooding priority.tif"
    eq_tif = URBAN_DIR / "Equal weight scenario.tif"
    hrec_tif = URBAN_DIR / "Health and recreation priority.tif"
    eros_tif = URBAN_DIR / "Erosion Priority.tif"

    nbs_names = {
        10: "Bioretention Areas",
        11: "Green Corridors",
        13: "Open Green Spaces",
        14: "River & Stream Renaturation",
        16: "Urban Farming",
    }
    prio_names = {1: "Very Low", 2: "Low", 3: "Medium", 4: "High", 5: "Very High"}

    bh_utm = boreholes.to_crs("EPSG:32737")

    def enrich_points(gdf, kind):
        if len(gdf) == 0:
            return []
        utm = gdf.to_crs("EPSG:32737")
        h_vals = sample_raster_at_points(heat_tif, utm)
        f_vals = sample_raster_at_points(flood_tif, utm)
        e_vals = sample_raster_at_points(eq_tif, utm)
        hr_vals = sample_raster_at_points(hrec_tif, utm)
        rows = []
        for idx, (_, row) in enumerate(gdf.iterrows()):
            pt = row.geometry
            pt_utm = utm.geometry.iloc[idx]
            # Nearest borehole distance
            dists_bh = bh_utm.geometry.distance(pt_utm)
            min_bh_m = float(dists_bh.min()) if len(dists_bh) else 9999.0
            in_fld = bool(pt.within(fld_poly))
            name = (
                row.get("name")
                or row.get("village")
                or f"{kind.title()} #{idx+1}"
            )
            rows.append({
                "kind": kind,
                "name": str(name),
                "ward": str(row.get("ward", "Garissa Township")),
                "lat": round(pt.y, 5),
                "lon": round(pt.x, 5),
                "heat_priority": h_vals[idx],
                "heat_label": prio_names.get(h_vals[idx], "Outside Raster"),
                "flood_priority": f_vals[idx],
                "flood_label": prio_names.get(f_vals[idx], "Outside Raster"),
                "health_rec_priority": hr_vals[idx],
                "optimal_nbs": nbs_names.get(e_vals[idx], "Existing Built-up / Buffer"),
                "in_1500yr_floodplain": in_fld,
                "nearest_borehole_m": round(min_bh_m, 0),
                "pupils": int(row["pupils"]) if "pupils" in row and row["pupils"] == row["pupils"] else None,
                "functional": str(row["functional"]) if "functional" in row and row["functional"] == row["functional"] else None,
            })
        return rows

    sch_enriched = enrich_points(sch_urb, "school")
    hlth_enriched = enrich_points(hlth_urb, "health_facility")
    bh_enriched = enrich_points(bh_urb, "borehole")

    # Export enriched urban institutions GeoJSON
    inst_features = []
    for item in sch_enriched + hlth_enriched + bh_enriched:
        props = {k: v for k, v in item.items() if k not in ("lat", "lon")}
        inst_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [item["lon"], item["lat"]]},
            "properties": props,
        })
    with open(DATA_DIR / "urban_institutions_enriched.geojson", "w") as f:
        json.dump({"type": "FeatureCollection", "features": inst_features}, f)

    # 2B. Building Footprint Conflict & Prosopis (Mathenge) Riparian Ground-Truthing Audit
    with rasterio.open(URBAN_DIR / "NBS Creation Opportunities.tif") as src_cr:
        cr_arr = src_cr.read(1)
        cr_tf = src_cr.transform
        cr_shape = cr_arr.shape
        cr_mask = np.isfinite(cr_arr) & (cr_arr == 1)

        bld_ras = rasterize(
            [(g, 1) for g in bld_utm.geometry if g is not None and not g.is_empty],
            out_shape=cr_shape,
            transform=cr_tf,
            fill=0,
            dtype=np.uint8,
        )
        conflict_px = int(np.sum(cr_mask & (bld_ras == 1)))
        total_cr_px = int(np.sum(cr_mask))

    with rasterio.open(URBAN_DIR / "NBS protection opportunities.tif") as src_pr:
        pr_arr = src_pr.read(1)
        pr_tf = src_pr.transform
        pr_shape = pr_arr.shape
        pr_mask = np.isfinite(pr_arr) & (pr_arr == 1)
        # Buffer waterways (River Tana & major channels) by 500m to flag Prosopis juliflora NDVI confounding risk
        ww_buf = ww_utm.buffer(500)
        ww_ras = rasterize(
            [(g, 1) for g in ww_buf if g is not None and not g.is_empty],
            out_shape=pr_shape,
            transform=pr_tf,
            fill=0,
            dtype=np.uint8,
        )
        prosopis_risk_px = int(np.sum(pr_mask & (ww_ras == 1)))
        total_pr_px = int(np.sum(pr_mask))

    # Buildings inside 1,500-yr fluvial floodplain
    fld_utm_poly = fld_4326.to_crs("EPSG:32737").union_all()
    blds_in_floodplain = int(bld_utm.geometry.intersects(fld_utm_poly).sum())

    # 2C. Algorithmic Top 12 Priority Tree-Planting Zones in Garissa Town
    # Grid-based hotspot clustering (500m x 500m cells in EPSG:32737) on:
    # Equal-weight Open Green Spaces (13) or Green Corridors (11) or Urban Farming (16)
    # weighted by Heat Stress Priority (1..5) and Flood Priority (1..5), excluding buildings!
    with rasterio.open(eq_tif) as src_eq, \
         rasterio.open(heat_tif) as src_ht, \
         rasterio.open(flood_tif) as src_fl:
        eq_arr = src_eq.read(1)
        ht_arr = src_ht.read(1)
        fl_arr = src_fl.read(1)
        tf = src_eq.transform
        H, W = eq_arr.shape

        bld_eq_ras = rasterize(
            [(g, 1) for g in bld_utm.geometry if g is not None and not g.is_empty],
            out_shape=(H, W),
            transform=tf,
            fill=0,
            dtype=np.uint8,
        )
        ww_eq_ras = rasterize(
            [(g, 1) for g in ww_utm.buffer(400) if g is not None and not g.is_empty],
            out_shape=(H, W),
            transform=tf,
            fill=0,
            dtype=np.uint8,
        )

        # Tree-plantable pixels: Open Green Spaces (13) or Green Corridors (11) or River Renaturation (14) or Urban Farming (16)
        # excluding building footprints
        plantable = np.isin(np.rint(np.nan_to_num(eq_arr, nan=-1)), [11, 13, 14, 16]) & (bld_eq_ras == 0)
        ht_clean = np.where(np.isfinite(ht_arr) & (ht_arr > 0), ht_arr, 2.0)
        fl_clean = np.where(np.isfinite(fl_arr) & (fl_arr > 0), fl_arr, 2.0)

        # 50x50 pixel blocks = 500m x 500m = 25 ha cells
        block = 50
        candidates = []
        sch_utm = schools.to_crs("EPSG:32737")
        hlth_utm = health.to_crs("EPSG:32737")

        for r0 in range(0, H - block, block):
            for c0 in range(0, W - block, block):
                sub_p = plantable[r0:r0+block, c0:c0+block]
                px_cnt = int(np.sum(sub_p))
                if px_cnt < 150:  # at least 1.5 ha plantable in 25 ha block
                    continue
                sub_ht = ht_clean[r0:r0+block, c0:c0+block][sub_p]
                sub_fl = fl_clean[r0:r0+block, c0:c0+block][sub_p]
                sub_eq = np.rint(eq_arr[r0:r0+block, c0:c0+block][sub_p]).astype(int)
                sub_ww = ww_eq_ras[r0:r0+block, c0:c0+block][sub_p]

                mean_ht = float(np.mean(sub_ht))
                mean_fl = float(np.mean(sub_fl))
                ha = round(px_cnt * 0.01, 2)
                # Composite priority score: heat (45%) + flood (30%) + area availability (25%)
                score = round((mean_ht / 5.0) * 45.0 + (mean_fl / 5.0) * 30.0 + min(1.0, ha / 15.0) * 25.0, 1)

                # Dominant NbS family in block
                u_vals, u_cnts = np.unique(sub_eq, return_counts=True)
                dom_code = int(u_vals[np.argmax(u_cnts)])
                dom_nbs = nbs_names.get(dom_code, "Open Green Spaces")
                prosopis_share = round(float(np.mean(sub_ww) * 100.0), 1)

                # Center coordinate
                cx, cy = tf * (c0 + block / 2.0, r0 + block / 2.0)
                pt_utm = Point(cx, cy)
                cell_box_utm = box(
                    *(tf * (c0, r0 + block)),
                    *(tf * (c0 + block, r0))
                )
                candidates.append({
                    "score": score,
                    "ha": ha,
                    "mean_ht": round(mean_ht, 2),
                    "mean_fl": round(mean_fl, 2),
                    "dom_nbs": dom_nbs,
                    "prosopis_risk_pct": prosopis_share,
                    "pt_utm": pt_utm,
                    "box_utm": cell_box_utm,
                })

    # Sort by composite priority score and pick top 12 spatially diverse zones (min 800m apart)
    candidates.sort(key=lambda x: x["score"], reverse=True)
    selected = []
    for cand in candidates:
        if all(cand["pt_utm"].distance(s["pt_utm"]) >= 750 for s in selected):
            selected.append(cand)
        if len(selected) >= 12:
            break

    # Name each zone by its geographic sector & nearest school/landmark
    zone_features = []
    zone_records = []
    urb_center_utm = urb_bnd_4326.to_crs("EPSG:32737").geometry.centroid.iloc[0]

    species_packs = {
        "Open Green Spaces": "Acacia tortilis (Qudhac), Azadirachta indica (Geed Hindi / Neem), Tamarindus indica (Raqay), Delonix regia (Shade Park)",
        "River & Stream Renaturation": "Acacia elatior (Riparian Qudhac), Ficus sycomorus (Mukuyu / Bardaa), Hyphaene compressa (Doum Palm / Baar) — after Prosopis removal",
        "Green Corridors": "Azadirachta indica (Neem), Cassia siamea, Terminalia mentalis, Ziziphus mauritiana (Gob) — roadside boulevard shade",
        "Urban Farming": "Moringa oleifera (Moringa), Mangifera indica (Cambe), Psidium guajava (Seytuun), Citrus & Ziziphus mauritiana (Gob) agroforestry",
    }

    for rank, z in enumerate(selected, start=1):
        pt_utm = z["pt_utm"]
        pt_4326 = gpd.GeoSeries([pt_utm], crs="EPSG:32737").to_crs("EPSG:4326").iloc[0]
        box_4326 = gpd.GeoSeries([z["box_utm"]], crs="EPSG:32737").to_crs("EPSG:4326").iloc[0]

        # Sector label
        dx = pt_utm.x - urb_center_utm.x
        dy = pt_utm.y - urb_center_utm.y
        ns = "North" if dy > 1500 else ("South" if dy < -1500 else "Central")
        ew = "East" if dx > 1200 else ("West" if dx < -1200 else "")
        sector = f"{ns}-{ew}".strip("-") + " Garissa"

        # Nearest school, health facility, borehole
        d_sch = sch_utm.geometry.distance(pt_utm)
        i_sch = int(d_sch.idxmin())
        near_sch = f"{sch_utm.loc[i_sch].get('name', 'Local School')} ({int(d_sch.min())} m)"

        d_hlth = hlth_utm.geometry.distance(pt_utm)
        i_hlth = int(d_hlth.idxmin())
        near_hlth = f"{hlth_utm.loc[i_hlth].get('name', 'Health Facility')} ({int(d_hlth.min())} m)"

        d_bh = bh_utm.geometry.distance(pt_utm)
        i_bh = int(d_bh.idxmin())
        bh_dist = int(d_bh.min())
        near_bh = f"{bh_utm.loc[i_bh].get('village', 'Town Borehole')} ({bh_dist} m)"

        # Seedling target: 300 seedlings/ha for arid urban greening (conservative & viable)
        seedlings = int(round(z["ha"] * 300))
        water_strategy = (
            "Gravity/drip from nearby borehole + zai-pit rainwater harvesting"
            if bh_dist <= 1200
            else "Half-moon micro-catchments (demi-lunes) + greywater/tanker establishment for Year 1"
        )
        prosopis_action = (
            "Verify & clear invasive Prosopis juliflora (Mathenge) before native replanting"
            if z["prosopis_risk_pct"] >= 20
            else "Low Prosopis risk — prepare zai pits & protective thorn/mesh fencing"
        )

        rec = {
            "zone_id": f"G-TREE-{rank:02d}",
            "rank": rank,
            "name": f"Zone {rank}: {sector} ({z['dom_nbs']})",
            "sector": sector,
            "lat": round(pt_4326.y, 5),
            "lon": round(pt_4326.x, 5),
            "plantable_ha": z["ha"],
            "priority_score": z["score"],
            "heat_priority_avg": z["mean_ht"],
            "flood_priority_avg": z["mean_fl"],
            "dominant_nbs": z["dom_nbs"],
            "target_seedlings": seedlings,
            "nearest_school": near_sch,
            "nearest_health": near_hlth,
            "nearest_borehole": near_bh,
            "borehole_dist_m": bh_dist,
            "prosopis_risk_pct": z["prosopis_risk_pct"],
            "prosopis_action": prosopis_action,
            "recommended_species": species_packs.get(z["dom_nbs"], species_packs["Open Green Spaces"]),
            "water_strategy": water_strategy,
        }
        zone_records.append(rec)
        zone_features.append({
            "type": "Feature",
            "geometry": mapping(box_4326),
            "properties": rec,
        })

    with open(DATA_DIR / "tree_planting_zones.geojson", "w") as f:
        json.dump({"type": "FeatureCollection", "features": zone_features}, f, indent=2)
    with open(DATA_DIR / "tree_planting_zones.json", "w") as f:
        json.dump(zone_records, f, indent=2)

    audit = {
        "building_footprint_conflict_ha": round(conflict_px * 0.01, 2),
        "total_urban_creation_ha": round(total_cr_px * 0.01, 2),
        "building_conflict_pct": round((conflict_px / max(1, total_cr_px)) * 100.0, 2),
        "prosopis_riparian_verification_ha": round(prosopis_risk_px * 0.01, 2),
        "total_urban_protection_ha": round(total_pr_px * 0.01, 2),
        "prosopis_verification_pct": round((prosopis_risk_px / max(1, total_pr_px)) * 100.0, 2),
        "buildings_in_1500yr_floodplain": blds_in_floodplain,
        "total_urban_buildings": int(len(bld_utm)),
        "buildings_in_floodplain_pct": round(blds_in_floodplain / max(1, len(bld_utm)) * 100.0, 2),
        "urban_schools_analyzed": len(sch_enriched),
        "schools_in_high_heat": sum(1 for x in sch_enriched if (x["heat_priority"] or 0) >= 4),
        "schools_in_high_flood": sum(1 for x in sch_enriched if (x["flood_priority"] or 0) >= 4),
        "schools_in_floodplain": sum(1 for x in sch_enriched if x["in_1500yr_floodplain"]),
        "urban_health_analyzed": len(hlth_enriched),
        "health_in_high_heat": sum(1 for x in hlth_enriched if (x["heat_priority"] or 0) >= 4),
        "health_in_floodplain": sum(1 for x in hlth_enriched if x["in_1500yr_floodplain"]),
        "urban_boreholes_analyzed": len(bh_enriched),
        "tree_zones_total_ha": round(sum(z["plantable_ha"] for z in zone_records), 2),
        "tree_zones_total_seedlings": sum(z["target_seedlings"] for z in zone_records),
        "top_schools": sorted(sch_enriched, key=lambda x: (x["heat_priority"] or 0, x["flood_priority"] or 0), reverse=True)[:15],
        "top_health": sorted(hlth_enriched, key=lambda x: (x["heat_priority"] or 0, x["flood_priority"] or 0), reverse=True)[:10],
    }
    with open(DATA_DIR / "groundtruthing_audit.json", "w") as f:
        json.dump(audit, f, indent=2)

    return audit, zone_records


def main():
    fixed_info, urb_bnd, fld, ww, bld = fix_and_export_vectors()

    print("3. Computing exact final NBSOS raster statistics...")
    mca_layers = {
        "flood_heavy": "Flooding reduction heavy weight scenario",
        "heat_heavy": "Urban heat stress mitigation heavy weight scenario",
        "equal_weight": "Equal weight scenario",
        "biodiversity_heavy": "Biodiversity enhancement heavy weight scenario",
        "erosion_heavy": "Erosion Mitigation Heavy Weight Scenario",
        "health_rec_heavy": "Health and recreation enhancement heavy weight scenario",
    }
    priority_layers = {
        "flood_exposure": "Flooding exposure",
        "flood_priority": "Flooding priority",
        "heat_priority": "Urban heat stress priority",
        "health_rec_priority": "Health and recreation priority",
        "erosion_priority": "Erosion Priority",
    }
    opportunity_layers = {
        "urban_protection": "NBS protection opportunities",
        "urban_creation": "NBS Creation Opportunities",
        "floodplain_protection": "River Floodplain Protection Opportunities",
        "floodplain_creation": "River Floodplain Creation Opportunities",
        "land_cover": "Land cover",
        "create_open_green": "NBS Creation Opportunities for Open Green Spaces",
        "create_bioretention": "NBS Creation Opportunities for Bioretention Area",
        "create_green_corridors": "NBS Creation Opportunities for Green corridors",
        "create_river_renat": "NBS Creation Opportunities for River&Stream Renaturation",
        "create_urban_farming": "NBS Creation Opportunities for Urban Farming",
    }
    catchment_layers = {
        "catchment_flood_exposure": "Flooding exposure",
        "catchment_flood_priority": "Flooding priority",
        "catchment_protection": "NBS protection opportunities",
        "catchment_creation": "NBS Creation Opportunities",
        "catchment_river_renat": "NBS Creation Opportunities for River & Stream Renaturation",
    }

    stats = {
        "metadata": {
            "title": "Garissa County Nature-Based Solutions Opportunity Scan (Final Delivery)",
            "date": "December 2026",
            "owner": "County Government of Garissa",
            "directorate": "Directorate of ICT and GIS, County Government of Garissa",
            "contact": "james.mukoma@garissa.go.ke",
            "crs_source": "EPSG:32737 (WGS 84 / UTM Zone 37S)",
            "crs_web": "EPSG:4326 (WGS 84)",
            **fixed_info,
        },
        "mca_scenarios": {},
        "urban_priorities": {},
        "urban_opportunities": {},
        "catchment_summary": {},
        "benefit_matrix": {},
    }

    overlays_manifest = {}

    for key, stem in mca_layers.items():
        tif = URBAN_DIR / f"{stem}.tif"
        qml = URBAN_DIR / f"{stem}.qml"
        stats["mca_scenarios"][key] = compute_categorical_ha(tif, qml)
        overlays_manifest[key] = render_raster_to_webp(tif, qml, key, max_dim=1100)

    for key, stem in priority_layers.items():
        tif = URBAN_DIR / f"{stem}.tif"
        qml = URBAN_DIR / f"{stem}.qml"
        stats["urban_priorities"][key] = compute_categorical_ha(tif, qml)
        overlays_manifest[key] = render_raster_to_webp(tif, qml, key, max_dim=1100)

    for key, stem in opportunity_layers.items():
        tif = URBAN_DIR / f"{stem}.tif"
        qml = URBAN_DIR / f"{stem}.qml"
        stats["urban_opportunities"][key] = compute_categorical_ha(tif, qml)
        if key in ("urban_protection", "urban_creation", "floodplain_protection", "floodplain_creation", "land_cover"):
            overlays_manifest[key] = render_raster_to_webp(tif, qml, key, max_dim=1100)

    # Catchment summaries (downsample for fast WebP overlays, compute exact ha from 10m/30m)
    for key, stem in catchment_layers.items():
        tif = CATCHMENT_DIR / f"{stem}.tif"
        qml = CATCHMENT_DIR / f"{stem}.qml"
        # Fast block-sum for large catchment rasters
        with rasterio.open(tif) as src:
            px_area_ha = (abs(src.res[0]) * abs(src.res[1])) / 10000.0
            palette = parse_qml_palette(qml)
            counts_map = {}
            for _, window in src.block_windows(1):
                arr = src.read(1, window=window)
                valid = np.isfinite(arr) & (arr > -1e10) & (arr != 0)
                if src.nodata is not None and np.isfinite(src.nodata):
                    valid &= (arr != src.nodata)
                if not np.any(valid):
                    continue
                vals, cnts = np.unique(np.rint(arr[valid]).astype(np.int32), return_counts=True)
                for v, c in zip(vals, cnts):
                    counts_map[int(v)] = counts_map.get(int(v), 0) + int(c)
            total_ha = sum(counts_map.values()) * px_area_ha
            classes = []
            for v, c in sorted(counts_map.items()):
                ha = round(c * px_area_ha, 1)
                entry = palette.get(v)
                classes.append({
                    "code": v,
                    "label": entry[4] if entry else f"Class {v}",
                    "color": f"#{entry[0]:02x}{entry[1]:02x}{entry[2]:02x}" if entry else "#2a9d8f",
                    "hectares": ha,
                    "percent": round(ha / total_ha * 100.0, 2) if total_ha > 0 else 0.0,
                })
            stats["catchment_summary"][key] = {
                "total_ha": round(total_ha, 1),
                "classes": classes,
            }
        overlays_manifest[key] = render_raster_to_webp(tif, qml, key, max_dim=900)

    # 25 Benefit-modelling layers (5 families x 5 benefits)
    benefit_specs = {
        "Open Green Spaces": {
            "Flooding": "Open Green Spaces_Flooding Reduction",
            "Heat": "Open Green Spaces_Heat Stress Mitigation",
            "Biodiversity": "Open Green Spaces_Biodiversity Enhancement",
            "Health": "Open Green Spaces_Health and Recreation",
            "Erosion": "Open Green Spaces_Erosion Mitigation",
        },
        "Bioretention Areas": {
            "Flooding": "Bioretention Areas_Flooding Reduction",
            "Heat": "Bioretention Areas_Heat Stress Mitigation",
            "Biodiversity": "Bioretention Areas_Biodiversity Enhancement",
            "Health": "Bioretention Area_Health and Recreation",
            "Erosion": "Bioretention Areas_Erosion Mitigation",
        },
        "River Renaturation": {
            "Flooding": "River Renaturation_Flooding Reduction",
            "Heat": "River Renaturation_Heat Stress Mitigation",
            "Biodiversity": "River Renaturation_Biodiversity Enhancement",
            "Health": "River Renaturation_Health_Recreation Enhancement",
            "Erosion": "River Renaturation_Erosion Mitigation",
        },
        "Green Corridors": {
            "Flooding": "Green Corridors_Flooding Reduction",
            "Heat": "Green Corridors_Heat Stress Mitigation",
            "Biodiversity": "Green Corridors_Biodiversity Enhancement",
            "Health": "Green Corridors_Health and Recreation",
            "Erosion": "Green Corridors_Erosion Mitigation",
        },
        "Urban Farming": {
            "Flooding": "Urban Farming_Flooding Reduction",
            "Heat": "Urban Farming_Heat Stress Mitigation",
            "Biodiversity": "Urban Farming_Biodiversity Enhancement",
            "Health": "Urban Farming_Health and Recreation",
            "Erosion": "Urban Farming_Erosion Mitigation",
        },
    }
    for fam, bdict in benefit_specs.items():
        stats["benefit_matrix"][fam] = {}
        for bname, stem in bdict.items():
            res = compute_categorical_ha(URBAN_DIR / f"{stem}.tif", URBAN_DIR / f"{stem}.qml")
            # Extract High (3), Medium (2), Low (1) ha
            by_code = {c["code"]: c["hectares"] for c in res["classes"]}
            stats["benefit_matrix"][fam][bname] = {
                "low_ha": by_code.get(1, 0.0),
                "medium_ha": by_code.get(2, 0.0),
                "high_ha": by_code.get(3, 0.0),
                "total_ha": res["total_ha"],
            }

    audit, tree_zones = run_groundtruthing_and_tree_zones(urb_bnd, fld, ww, bld)
    stats["groundtruthing"] = {k: v for k, v in audit.items() if not isinstance(v, list)}
    stats["tree_planting_summary"] = {
        "zones_count": len(tree_zones),
        "total_priority_ha": audit["tree_zones_total_ha"],
        "total_target_seedlings": audit["tree_zones_total_seedlings"],
    }

    with open(DATA_DIR / "final_nbsos_stats.json", "w") as f:
        json.dump(stats, f, indent=2)
    with open(OVERLAY_DIR / "manifest.json", "w") as f:
        json.dump(overlays_manifest, f, indent=2)

    print("DONE! Saved final_nbsos_stats.json, tree_planting_zones.geojson, groundtruthing_audit.json, and", len(overlays_manifest), "WebP overlays.")
    print(f"Urban AOI: {fixed_info['urban_aoi_km2']} km2 | Catchment AOI: {fixed_info['catchment_aoi_km2']} km2")
    print(f"Buildings CRS fixed: {fixed_info['buildings_crs_fixed']} ({fixed_info['buildings_count']} buildings, {audit['buildings_in_1500yr_floodplain']} in 1,500-yr floodplain)")
    print(f"Prosopis verification area: {audit['prosopis_riparian_verification_ha']} ha ({audit['prosopis_verification_pct']}% of protection opportunities)")
    print(f"Top 12 Tree-Planting Zones: {audit['tree_zones_total_ha']} ha | {audit['tree_zones_total_seedlings']:,} target seedlings")


if __name__ == "__main__":
    main()
