/**
 * GARISSA NBSOS — Google Earth Engine app  (paste into https://code.earthengine.google.com)
 * Cloud project: garissadrm  (same project as the earlier GARISSADRM GEE work)
 *
 * Layers
 *  1. Sentinel-1 SAR flood mapping – change detection (before vs after), permanent water removed (JRC GSW)
 *  2. CHIRPS rainfall: season total and anomaly vs 1991–2020 climatology (El Niño monitor)
 *  3. ESA WorldCover 2021 + Dynamic World (latest) land cover
 *  4. MODIS NDVI anomaly (land degradation / rangeland stress)
 *  5. HydroSHEDS flow accumulation -> lagha network; sand-dam / water-pan suitability screen
 *  6. Exports: flood polygons & rasters to Drive / assets for NBSOS/data
 * Edit the DATES block for each new event (e.g. OND 2026).
 */
// ---------------- AOI ----------------
var county = ee.FeatureCollection('FAO/GAUL/2015/level1').filter(ee.Filter.eq('ADM1_NAME', 'Garissa'));
var town = ee.Geometry.Rectangle([39.55, -0.58, 39.78, -0.36]);
Map.centerObject(county, 8); Map.setOptions('HYBRID');
Map.addLayer(ee.Image().byte().paint(county, 1, 4), {palette: ['#e9c46a']}, 'Garissa County (glow)');
Map.addLayer(ee.Image().byte().paint(county, 1, 1.5), {palette: ['#8b3a1e']}, 'Garissa County');

// ---------------- DATES (edit) ----------------
var BEFORE = ['2023-09-01', '2023-10-15'];   // dry reference
var AFTER  = ['2023-11-18', '2023-12-05'];   // El Niño 2023 peak (UNOSAT mapped 24–28 Nov)
var SEASON = ['2023-10-01', '2023-12-31'];   // OND season for CHIRPS
// For OND 2026 use e.g. BEFORE ['2026-09-01','2026-10-10'], AFTER = last 12 days, SEASON ['2026-10-01', today]

// ---------------- 1. Sentinel-1 flood mapping ----------------
var s1 = ee.ImageCollection('COPERNICUS/S1_GRD').filterBounds(county)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV')).select('VV');
var before = s1.filterDate(BEFORE[0], BEFORE[1]).median().focal_median(30, 'circle', 'meters');
var after  = s1.filterDate(AFTER[0], AFTER[1]).min().focal_median(30, 'circle', 'meters');
var gsw = ee.Image('JRC/GSW1_4/GlobalSurfaceWater');
var slope = ee.Terrain.slope(ee.Image('USGS/SRTMGL1_003'));
var flood = after.lt(-18).and(before.subtract(after).gt(3))
  .and(gsw.select('seasonality').unmask(0).lt(10))
  .and(slope.lt(5)).selfMask().clip(county.geometry().buffer(5000));
Map.addLayer(after.clip(county), {min: -25, max: 0}, 'S1 VV after (dB)', false);
Map.addLayer(flood, {palette: ['#00b4d8']}, '🌊 S1 flood water (change detection)');
var floodHa = flood.multiply(ee.Image.pixelArea()).divide(1e4).reduceRegion({reducer: ee.Reducer.sum(), geometry: county.geometry(), scale: 30, maxPixels: 1e13, tileScale: 4});
print('Flood area in county (ha)', floodHa);

// ---------------- 2. CHIRPS rainfall & anomaly ----------------
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY');
var seasonTot = chirps.filterDate(SEASON[0], SEASON[1]).sum().clip(county);
var m0 = ee.Date(SEASON[0]).get('month'), m1 = ee.Date(SEASON[1]).get('month');
var clim = ee.ImageCollection(ee.List.sequence(1991, 2020).map(function (y) {
  var s = ee.Date.fromYMD(y, m0, 1), e = ee.Date.fromYMD(y, m1, 1).advance(1, 'month');
  return chirps.filterDate(s, e).sum();
})).mean().clip(county);
var anom = seasonTot.divide(clim).multiply(100);
Map.addLayer(seasonTot, {min: 0, max: 600, palette: ['#fff7bc', '#7fcdbb', '#2c7fb8', '#253494', '#7b2cbf']}, '🌧 CHIRPS season total (mm)', false);
Map.addLayer(anom, {min: 50, max: 300, palette: ['#8c510a', '#f6e8c3', '#c7eae5', '#35978f', '#01665e', '#003c30']}, '🌧 CHIRPS % of 1991–2020', false);
print('County mean season rain (mm)', seasonTot.reduceRegion(ee.Reducer.mean(), county, 5000));
print('County mean % of normal', anom.reduceRegion(ee.Reducer.mean(), county, 5000));

// ---------------- 3. Land cover ----------------
var wc = ee.ImageCollection('ESA/WorldCover/v200').first().clip(county);
Map.addLayer(wc, {bands: ['Map']}, '🗺 ESA WorldCover 2021', false);
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(town).filterDate(ee.Date(Date.now()).advance(-90, 'day'), ee.Date(Date.now())).select('label').mode().clip(town);
Map.addLayer(dw, {min: 0, max: 8, palette: ['419bdf', '397d49', '88b053', '7a87c6', 'e49635', 'dfc35a', 'c4281b', 'a59b8f', 'b39fe1']}, '🏙 Dynamic World – Garissa Town (last 90 d)', false);

// ---------------- 4. NDVI anomaly (land degradation) ----------------
var modis = ee.ImageCollection('MODIS/061/MOD13Q1').select('NDVI');
var nowN = modis.filterDate(ee.Date(Date.now()).advance(-64, 'day'), ee.Date(Date.now())).mean();
var refN = modis.filter(ee.Filter.calendarRange(ee.Date(Date.now()).advance(-64, 'day').get('month'), ee.Date(Date.now()).get('month'), 'month')).filterDate('2003-01-01', '2022-12-31').mean();
var ndviAnom = nowN.subtract(refN).multiply(0.0001).clip(county);
Map.addLayer(ndviAnom, {min: -0.2, max: 0.2, palette: ['#8c2d04', '#fdae6b', '#ffffff', '#a1d99b', '#006d2c']}, '🌿 NDVI anomaly (last 64 d)', false);

// ---------------- 5. Laghas & NBS suitability ----------------
var acc = ee.Image('WWF/HydroSHEDS/15ACC').clip(county);        // upstream cells (15 arc-sec)
var laghas = acc.gt(60).selfMask();                               // ≈ ≥15 km²
Map.addLayer(laghas, {palette: ['#f77f00']}, '〰 Lagha network (HydroSHEDS ≥15 km²)', false);
var dem = ee.Image('USGS/SRTMGL1_003');
var slp = ee.Terrain.slope(dem);
var shrubGrass = wc.select('Map').eq(20).or(wc.select('Map').eq(30)).or(wc.select('Map').eq(60));
// sand dam: channel, 15–400 km², slope 0.3–3° ; water pan: near channel (<500 m), flat (<0.6°), shrub/grass/bare
var sandDam = laghas.and(acc.lt(1600)).and(slp.gt(0.3)).and(slp.lt(3)).selfMask();
var nearCh = laghas.unmask(0).focal_max(500, 'circle', 'meters');
var pan = nearCh.and(slp.lt(0.6)).and(shrubGrass).and(gsw.select('occurrence').unmask(0).lt(5)).selfMask();
Map.addLayer(pan.clip(county), {palette: ['#48cae4']}, '💧 Water-pan suitable land', false);
Map.addLayer(sandDam.clip(county), {palette: ['#bc6c25']}, '🧱 Sand-dam suitable reaches', false);

// ---------------- 6. Exports ----------------
Export.image.toDrive({image: flood.toByte(), description: 'Garissa_S1_flood', folder: 'GARISSADRM', region: county.geometry(), scale: 20, maxPixels: 1e13});
Export.table.toDrive({collection: flood.reduceToVectors({geometry: county.geometry().buffer(5000), scale: 30, maxPixels: 1e13, tileScale: 4}), description: 'Garissa_S1_flood_polygons', folder: 'GARISSADRM', fileFormat: 'GeoJSON'});
Export.image.toDrive({image: anom.toFloat(), description: 'Garissa_CHIRPS_anomaly', folder: 'GARISSADRM', region: county.geometry(), scale: 5000});

// ---------------- UI panel ----------------
var panel = ui.Panel({style: {width: '300px', padding: '8px'}});
panel.add(ui.Label('Garissa NBSOS · Earth Engine', {fontWeight: 'bold', fontSize: '18px', color: '#8b3a1e'}));
panel.add(ui.Label('Sentinel-1 flood change detection, CHIRPS El Niño anomaly, land cover, NDVI anomaly and NBS suitability. Edit the DATES block for new events.'));
panel.add(ui.Label('Platform: http://localhost:8000 (NBSOS/server.py)', {color: '#0e9aa7'}));
ui.root.insert(0, panel);
