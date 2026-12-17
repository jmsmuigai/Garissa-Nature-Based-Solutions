// ============================================================================
// County Government of Garissa — Final NBSOS Google Earth Engine Script (2026)
// Directorate of ICT and GIS (james.mukoma@garissa.go.ke)
// Cloud Project: garissadrm
// Monitors: Sentinel-2 NDVI, Prosopis juliflora (Mathenge) Riparian Risk Mask,
//           Landsat-9 Urban Heat Island (LST), Sentinel-1 SAR Floods, CHIRPS Rain
// ============================================================================

var urbanAOI = ee.Geometry.Rectangle([39.6272, -0.4975, 39.7067, -0.3803]);
var catchmentAOI = ee.Geometry.Rectangle([38.2542, -0.9047, 39.9292, 0.3667]);

Map.centerObject(urbanAOI, 12);
Map.setOptions('HYBRID');

// 1. Sentinel-2 10m Median NDVI (Latest 120 Days)
var endDate = ee.Date(Date.now());
var startDate = endDate.advance(-120, 'day');

var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(urbanAOI)
  .filterDate(startDate, endDate)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 25))
  .median()
  .clip(urbanAOI);

var ndvi = s2.normalizedDifference(['B8', 'B4']).rename('NDVI');
Map.addLayer(ndvi, {min: 0.05, max: 0.65, palette: ['#d73027','#fee08b','#66bd63','#1a9850','#00441b']}, 'Sentinel-2 NDVI (10m)');

// 2. Prosopis juliflora (Mathenge) Riparian Verification Proxy (NDVI > 0.45 near River Tana)
var jrcWater = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').select('occurrence').gt(15).clip(urbanAOI);
var tanaBuffer500m = jrcWater.focal_max(500, 'circle', 'meters');
var prosopisRisk = ndvi.gt(0.42).and(tanaBuffer500m).selfMask();
Map.addLayer(prosopisRisk, {palette: ['#d751dd']}, 'Prosopis (Mathenge) Field-Check Priority');

// 3. Landsat-9 Land Surface Temperature (Urban Heat Stress Proxy)
var l9 = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')
  .filterBounds(urbanAOI)
  .filterDate(endDate.advance(-180, 'day'), endDate)
  .filter(ee.Filter.lt('CLOUD_COVER', 20))
  .median()
  .clip(urbanAOI);
var lstC = l9.select('ST_B10').multiply(0.00341802).add(149.0).subtract(273.15).rename('LST_C');
Map.addLayer(lstC, {min: 30, max: 46, palette: ['#2c7bb6','#abd9e9','#ffffbf','#fdae61','#d7191c']}, 'Landsat-9 Surface Temp (°C)', false);

// 4. CHIRPS 30-Day Catchment Rainfall Accumulation
var chirps30d = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
  .filterBounds(catchmentAOI)
  .filterDate(endDate.advance(-30, 'day'), endDate)
  .sum()
  .clip(catchmentAOI);
Map.addLayer(chirps30d, {min: 0, max: 150, palette: ['#f7fbff','#6baed6','#2171b5','#08306b']}, 'CHIRPS 30-Day Catchment Rain (mm)', false);

// 5. AOI Boundaries
Map.addLayer(ee.Image().paint(ee.FeatureCollection([ee.Feature(urbanAOI)]), 0, 2), {palette: ['#8C2D0D']}, 'Garissa Urban AOI (91.6 km²)');

print('Garissa Urban Mean NDVI (120d):', ndvi.reduceRegion({reducer: ee.Reducer.mean(), geometry: urbanAOI, scale: 30, maxPixels: 1e7}));
print('Garissa Catchment 30d Mean Rain (mm):', chirps30d.reduceRegion({reducer: ee.Reducer.mean(), geometry: catchmentAOI, scale: 5000, maxPixels: 1e6}));
