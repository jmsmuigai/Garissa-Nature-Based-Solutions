"""
Garissa NBSOS — one-click QGIS project builder (QGIS 3.28+)
===========================================================
QGIS > Plugins > Python Console > Show Editor > open this file > Run.

Loads all NBSOS layers from NBSOS/data with the web platform's styling:
 * glowing multi-stroke county boundary, colour-coded sub-counties with labels
 * laghas coloured by class (I–IV) with widths by catchment, and a hazard-style copy
 * UNOSAT flood extents 2023/2024, affected buildings
 * schools / health coloured by flood exposure, water pans, boreholes
 * NBS candidate sites by type, animated-look diversion channels, storage areas
 * Seven Forks dams, Tana flow path, upper catchments
 * SRTM hillshade/elevation, slope, LUC2010, WorldPop overlays (georeferenced webp)
 * Esri World Imagery + Google Hybrid + OpenTopoMap XYZ basemaps
 * an A3 print layout with county logo, legend, scale bar and north arrow
"""
import os
from qgis.core import (QgsProject, QgsVectorLayer, QgsRasterLayer, QgsSymbol, QgsRendererCategory,
    QgsCategorizedSymbolRenderer, QgsSingleSymbolRenderer, QgsSimpleLineSymbolLayer, QgsLineSymbol,
    QgsFillSymbol, QgsMarkerSymbol, QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings,
    QgsVectorLayerSimpleLabeling, QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLegend, QgsLayoutItemLabel,
    QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes, QgsRectangle,
    QgsLayerTreeGroup, QgsCoordinateReferenceSystem)
from qgis.PyQt.QtGui import QColor, QFont

# ---- locate NBSOS folder ----
try:
    HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:
    HERE = os.path.expanduser('~/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS')
DATA = os.path.join(HERE, 'data'); OV = os.path.join(HERE, 'assets', 'overlays'); IMG = os.path.join(HERE, 'assets', 'img')
proj = QgsProject.instance(); root = proj.layerTreeRoot()
proj.setCrs(QgsCoordinateReferenceSystem('EPSG:4326'))

def group(name):
    g = root.findGroup(name)
    return g if g else root.addGroup(name)

def vec(fname, name, grp):
    lyr = QgsVectorLayer(os.path.join(DATA, fname), name, 'ogr')
    if not lyr.isValid():
        print('⚠ could not load', fname); return None
    proj.addMapLayer(lyr, False); grp.addLayer(lyr); return lyr

def label(lyr, field, size=10, color='#15212b', buf='#ffffff'):
    s = QgsPalLayerSettings(); s.fieldName = field
    f = QgsTextFormat(); f.setFont(QFont('Arial', size, QFont.Bold)); f.setSize(size); f.setColor(QColor(color))
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(1.2); b.setColor(QColor(buf)); f.setBuffer(b)
    s.setFormat(f); lyr.setLabeling(QgsVectorLayerSimpleLabeling(s)); lyr.setLabelsEnabled(True)

def cat(lyr, field, mapping, geom):
    cats = []
    for val, spec in mapping.items():
        if geom == 'line':
            sym = QgsLineSymbol.createSimple({'color': spec[0], 'width': str(spec[1]), 'capstyle': 'round'})
        elif geom == 'point':
            sym = QgsMarkerSymbol.createSimple({'name': spec[2] if len(spec) > 2 else 'circle', 'color': spec[0], 'size': str(spec[1]), 'outline_color': 'white', 'outline_width': '0.4'})
        else:
            sym = QgsFillSymbol.createSimple({'color': spec[0], 'outline_color': spec[0], 'outline_width': '0.6'})
        cats.append(QgsRendererCategory(val, sym, str(val)))
    lyr.setRenderer(QgsCategorizedSymbolRenderer(field, cats)); lyr.triggerRepaint()

# ---- basemaps ----
gb = group('00 · Basemaps')
for name, url in [('Esri World Imagery', 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'),
                  ('Google Hybrid', 'https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}'),
                  ('OpenTopoMap (terrain)', 'https://a.tile.opentopomap.org/{z}/{x}/{y}.png'),
                  ('CARTO Dark', 'https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png')]:
    r = QgsRasterLayer(f'type=xyz&url={url}&zmax=19&zmin=0', name, 'wms')
    if r.isValid():
        proj.addMapLayer(r, False); gb.addLayer(r)
        root.findLayer(r.id()).setItemVisibilityChecked(name == 'Esri World Imagery')

# ---- raster overlays (webp are georeferenced via world files written below) ----
gr = group('01 · Terrain, land cover & people')
import json
st = json.load(open(os.path.join(DATA, 'stats.json')))
(ymin, xmin), (ymax, xmax) = st['overlay_bounds']
for f, name in [('elevation_hillshade.webp', 'Elevation + hillshade (SRTM)'), ('slope.webp', 'Slope %'), ('lulc_2010.webp', 'Land cover 2010 (LUC2010)'), ('population_2019.webp', 'Population density 2019 (WorldPop)')]:
    p = os.path.join(OV, f)
    try:
        from PIL import Image; w, h = Image.open(p).size
    except Exception:
        w, h = 2200, 2299
    with open(p[:-5] + '.wld', 'w') as wf:
        wf.write(f"{(xmax-xmin)/w}\n0\n0\n{-(ymax-ymin)/h}\n{xmin+(xmax-xmin)/w/2}\n{ymax-(ymax-ymin)/h/2}\n")
    r = QgsRasterLayer(p, name)
    if r.isValid():
        r.setCrs(QgsCoordinateReferenceSystem('EPSG:4326')); r.renderer().setOpacity(0.75)
        proj.addMapLayer(r, False); gr.addLayer(r); root.findLayer(r.id()).setItemVisibilityChecked(False)

# ---- UNOSAT floods ----
gf = group('02 · UNOSAT flood evidence')
for f, n, c in [('flood_2023_viirs.geojson', 'Max flood Nov 2023 (VIIRS)', '#7209b7'), ('flood_2023_dadaab.geojson', 'Flood Dadaab Nov 2023', '#3a0ca3'),
                ('flood_2023_town.geojson', 'Flood Garissa City 26 Nov 2023', '#4361ee'), ('flood_2024_viirs.geojson', 'Max flood Apr 2024 (VIIRS)', '#90e0ef'),
                ('flood_2024_tana.geojson', 'Flood Tana 29 Apr 2024', '#0077b6'), ('flood_2024_town.geojson', 'Flood Garissa Town 05 May 2024 (PlanetScope)', '#00b4d8')]:
    l = vec(f, n, gf)
    if l: l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': c + '99', 'outline_color': c, 'outline_width': '0.2'})))
for f, n, c in [('structures_affected_2023.geojson', 'Potentially affected buildings 2023', '#ff006e'), ('structures_affected_2024.geojson', 'Flood-affected buildings 2024', '#fb5607')]:
    l = vec(f, n, gf)
    if l: l.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'color': c, 'size': '1.1', 'outline_style': 'no'})))

# ---- rivers & laghas ----
gh = group('03 · Rivers & laghas')
l = vec('contours_25m.geojson', 'Contours 25 m', gh)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color': '#8d6e63', 'width': '0.2'}))); root.findLayer(l.id()).setItemVisibilityChecked(False)
l = vec('laghas_classified.geojson', 'Laghas – flash-flood hazard', gh)
if l: cat(l, 'ff_hazard', {'Very High': ('#b5172a', 1.0), 'High': ('#e76f51', .7), 'Moderate': ('#e9c46a', .45), 'Low': ('#8ecae6', .3)}, 'line'); root.findLayer(l.id()).setItemVisibilityChecked(False)
l = vec('laghas_classified.geojson', 'Laghas – class (catchment)', gh)
if l: cat(l, 'lagha_class', {'I – Major lagha (≥2,000 km²)': ('#7b2cbf', 1.2), 'II – Large lagha (500–2,000 km²)': ('#e63946', .85), 'III – Medium lagha (100–500 km²)': ('#f77f00', .55), 'IV – Minor lagha / gully (15–100 km²)': ('#fcbf49', .3)}, 'line')
l = vec('garissa_town_laghas.geojson', 'Garissa Town drainage (60 m)', gh)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color': '#ff9f1c', 'width': '0.4'}))); root.findLayer(l.id()).setItemVisibilityChecked(False)
l = vec('tana_mainstem.geojson', 'River Tana', gh)
if l:
    s = QgsLineSymbol.createSimple({'color': '#90e0ef', 'width': '2.2'}); s.appendSymbolLayer(QgsSimpleLineSymbolLayer(QColor('#1d6fb8'), 1.1)); l.setRenderer(QgsSingleSymbolRenderer(s))

# ---- facilities ----
gs = group('04 · Schools, health & water')
EXPO = {'Very High': '#b5172a', 'High': '#e76f51', 'Moderate': '#e9a23b', 'Low': '#2a9d8f'}
l = vec('schools.geojson', 'Schools (flood exposure)', gs)
if l: cat(l, 'flood_exposure', {k: (v, 2.6, 'circle') for k, v in EXPO.items()}, 'point')
l = vec('health_facilities.geojson', 'Health facilities (flood exposure)', gs)
if l: cat(l, 'flood_exposure', {k: (v, 3.4, 'cross_fill') for k, v in EXPO.items()}, 'point')
l = vec('water_pans.geojson', 'Water pans', gs)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '#00b4d8', 'size': '1.8', 'outline_color': 'white'}))); root.findLayer(l.id()).setItemVisibilityChecked(False)
l = vec('boreholes.geojson', 'Boreholes', gs)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'triangle', 'color': '#023e8a', 'size': '2.2'}))); root.findLayer(l.id()).setItemVisibilityChecked(False)

# ---- NBS ----
gn = group('05 · Nature-based solutions (proposed)')
l = vec('tana_riparian_priority.geojson', 'Tana riparian restoration priority', gn)
if l: cat(l, 'priority', {'Very High': ('#1b4332', 2.4), 'High': ('#40916c', 2.0), 'Moderate': ('#95d5b2', 1.6), 'Low': ('#d8f3dc', 1.2)}, 'line')
l = vec('nbs_storage_areas.geojson', 'Storage / spreading areas', gn)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '#48cae4aa', 'outline_color': '#00a896'})))
l = vec('nbs_diversion_channels.geojson', 'Indicative diversion channels', gn)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color': '#00f5d4', 'width': '0.9', 'line_style': 'dash'})))
l = vec('nbs_candidate_sites.geojson', 'NBS candidate sites', gn)
if l:
    cat(l, 'nbs_type', {'Flood detention & retention basin (hafir)': ('#d62828', 4.2, 'square'), 'Garissa Town flash-flood interception (detention basin + green corridor)': ('#9d0208', 4.6, 'square'),
        'Sand dam / sub-surface dam': ('#bc6c25', 4, 'diamond'), 'Off-channel water pan (diversion-fed)': ('#0096c7', 4, 'circle'),
        'Check dams, gully plugs & re-greening (land restoration)': ('#2d6a4f', 3.6, 'triangle'), 'Flood-spreading bunds & spate irrigation (Zai/half-moons)': ('#e9a23b', 3.8, 'hexagon')}, 'point')
    label(l, 'site_id', 7, '#15212b')

# ---- Seven Forks ----
g7 = group('06 · Seven Forks → Garissa')
l = vec('upper_tana_catchments.geojson', 'Upper Tana catchments', g7)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '#9d4edd33', 'outline_color': '#9d4edd', 'outline_width': '0.6'})))
l = vec('tana_flowpath.geojson', 'Flood-wave route Masinga → Garissa', g7)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color': '#f72585', 'width': '1.2'})))
l = vec('seven_forks_dams.geojson', 'Seven Forks dams', g7)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#7b2cbf', 'size': '4'}))); label(l, 'name', 8, '#5a189a')
for g in (g7,): g.setItemVisibilityChecked(False)

# ---- boundaries on top ----
gbnd = group('07 · Boundaries & places')
l = vec('towns.geojson', 'Towns', gbnd)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'color': '#15212b', 'size': '2'}))); label(l, 'name', 9)
l = vec('refugee_camps.geojson', 'Dadaab refugee camps', gbnd)
if l: l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '#ff006e44', 'outline_color': '#ff006e'})))
l = vec('subcounties.geojson', 'Sub-counties', gbnd)
if l:
    pal = {'Balambala': '#e76f51', 'Garissa Township': '#2a9d8f', 'Dadaab': '#e9c46a', 'Lagdera': '#7b2cbf', 'Fafi': '#1d6fb8', 'Hulugho': '#f4a261', 'Ijara': '#52b788'}
    cats = [QgsRendererCategory(k, QgsFillSymbol.createSimple({'color': v + '30', 'outline_color': v, 'outline_width': '0.7', 'outline_style': 'dash'}), k) for k, v in pal.items()]
    l.setRenderer(QgsCategorizedSymbolRenderer('name', cats)); label(l, 'name', 11)
l = vec('county_boundary.geojson', 'Garissa County boundary', gbnd)
if l:
    s = QgsFillSymbol.createSimple({'style': 'no', 'outline_color': '#e9c46a88', 'outline_width': '2.4'})
    s.appendSymbolLayer(QgsFillSymbol.createSimple({'style': 'no', 'outline_color': '#f4a261', 'outline_width': '1.1'}).symbolLayer(0).clone())
    s.appendSymbolLayer(QgsFillSymbol.createSimple({'style': 'no', 'outline_color': '#8b3a1e', 'outline_width': '0.5', 'outline_style': 'dash'}).symbolLayer(0).clone())
    l.setRenderer(QgsSingleSymbolRenderer(s))

# move boundaries group to top
for g in [gbnd, g7, gn, gs, gh, gf, gr, gb]:
    clone = g.clone(); root.insertChildNode(len(root.children()), clone); root.removeChildNode(g)

# ---- A3 print layout ----
lm = proj.layoutManager()
for old in [x for x in lm.printLayouts() if x.name() == 'Garissa NBSOS A3']: lm.removeLayout(old)
lay = QgsPrintLayout(proj); lay.initializeDefaults(); lay.setName('Garissa NBSOS A3')
page = lay.pageCollection().pages()[0]; page.setPageSize('A3', page.Landscape)
m = QgsLayoutItemMap(lay); m.attemptMove(QgsLayoutPoint(10, 28, QgsUnitTypes.LayoutMillimeters)); m.attemptResize(QgsLayoutSize(300, 260, QgsUnitTypes.LayoutMillimeters))
m.setExtent(QgsRectangle(38.6, -2.1, 41.65, 1.08)); lay.addLayoutItem(m)
t = QgsLayoutItemLabel(lay); t.setText('Garissa NBSOS — From Laghas to Lifelines: flood evidence & nature-based solutions'); t.setFont(QFont('Arial', 20, QFont.Bold))
t.attemptMove(QgsLayoutPoint(10, 8, QgsUnitTypes.LayoutMillimeters)); t.attemptResize(QgsLayoutSize(330, 14, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(t)
logo = QgsLayoutItemPicture(lay); logo.setPicturePath(os.path.join(IMG, 'garissa_logo.png')); logo.attemptMove(QgsLayoutPoint(385, 4, QgsUnitTypes.LayoutMillimeters)); logo.attemptResize(QgsLayoutSize(26, 26, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(logo)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(m); lg.setTitle('Legend'); lg.attemptMove(QgsLayoutPoint(315, 34, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(lg)
sb = QgsLayoutItemScaleBar(lay); sb.setStyle('Single Box'); sb.setLinkedMap(m); sb.applyDefaultSize(); sb.attemptMove(QgsLayoutPoint(14, 272, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(sb)
na = QgsLayoutItemPicture(lay); na.setPicturePath(':/images/north_arrows/layout_default_north_arrow.svg'); na.attemptMove(QgsLayoutPoint(290, 32, QgsUnitTypes.LayoutMillimeters)); na.attemptResize(QgsLayoutSize(14, 18, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(na)
cr = QgsLayoutItemLabel(lay); cr.setText('County Government of Garissa · Data: UNOSAT/UNITAR, SRTM, HydroSHEDS, LUC2010, WorldPop, County GIS · NBS sites indicative – field validation required'); cr.setFont(QFont('Arial', 8))
cr.attemptMove(QgsLayoutPoint(10, 288, QgsUnitTypes.LayoutMillimeters)); cr.attemptResize(QgsLayoutSize(390, 6, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(cr)
lm.addLayout(lay)
try:
    iface.mapCanvas().setExtent(QgsRectangle(38.6, -2.1, 41.65, 1.08)); iface.mapCanvas().refresh()
except NameError:
    pass
print('✅ Garissa NBSOS QGIS project ready. Layout: Project > Layouts > "Garissa NBSOS A3". Save with Project > Save As (e.g. NBSOS/qgis/Garissa_NBSOS.qgz).')
