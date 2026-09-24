/* Garissa NBSOS — interactive map dashboard (Leaflet, all open data) */
(async function(){
const $=s=>document.querySelector(s);
const fmt=(n,d=0)=>n==null||n===''||isNaN(n)?(n??'—'):Number(n).toLocaleString('en-US',{maximumFractionDigits:d});
const stats=await fetch('data/stats.json').then(r=>r.json()).catch(()=>({}));
const OB=stats.overlay_bounds||[[-2.0656,38.6288],[1.0259,41.5926]];
const canvas=L.canvas({padding:.5});
const map=window._map=L.map('map',{zoomControl:true,preferCanvas:false,minZoom:5,maxZoom:19}).setView([-0.45,40.1],7);
L.control.scale({imperial:false}).addTo(map);
map.createPane('rasters').style.zIndex=350; map.createPane('polys').style.zIndex=400; map.createPane('lines').style.zIndex=450; map.createPane('pts').style.zIndex=600; map.createPane('top').style.zIndex=650;

/* ---------------- basemaps (map types) ---------------- */
const yday=new Date(Date.now()-86400000).toISOString().slice(0,10);
const esriRef=()=>L.layerGroup([L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}',{maxZoom:19}),L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,opacity:.7})]);
const BASE={
 hybrid:{n:'Hybrid',l:()=>L.layerGroup([L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Imagery © Esri, Maxar, Earthstar Geographics'}),esriRef()])},
 google:{n:'Google Hybrid',l:()=>L.tileLayer('https://mt{s}.google.com/vt/lyrs=y&x={x}&y={y}&z={z}',{subdomains:'0123',maxZoom:20,attribution:'© Google'})},
 terrain:{n:'Terrain',l:()=>L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{maxZoom:17,attribution:'© OpenTopoMap (CC-BY-SA), © OpenStreetMap'})},
 dark:{n:'Dark',l:()=>L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',{maxZoom:19,attribution:'© CARTO © OpenStreetMap'})},
 light:{n:'Light',l:()=>L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',{maxZoom:19,attribution:'© CARTO © OpenStreetMap'})},
 s2:{n:'Sentinel-2',l:()=>L.tileLayer('https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2021_3857/default/g/{z}/{y}/{x}.jpg',{maxZoom:17,attribution:'Sentinel-2 cloudless 2021 © EOX IT Services (CC BY-NC-SA 4.0), contains modified Copernicus data'})},
 modis:{n:'Satellite yesterday',l:()=>L.layerGroup([L.tileLayer(`https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MODIS_Terra_CorrectedReflectance_TrueColor/default/${yday}/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg`,{maxNativeZoom:9,maxZoom:14,attribution:`NASA GIBS MODIS Terra ${yday}`}),esriRef()])},
 osm:{n:'OpenStreetMap',l:()=>L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap contributors'})}};
let curBase=null,curBaseKey=null;
function setBase(k){if(curBase)map.removeLayer(curBase);curBase=BASE[k].l();curBase.addTo(map);curBaseKey=k;
 document.querySelectorAll('#basemaps button,#maptop button').forEach(b=>b.classList.toggle('on',b.dataset.k===k));}
$('#basemaps').innerHTML=Object.entries(BASE).map(([k,v])=>`<button data-k="${k}">${v.n}</button>`).join('');
$('#maptop').innerHTML=['hybrid','terrain','dark','light','s2'].map(k=>`<button data-k="${k}">${BASE[k].n}</button>`).join('');
document.querySelectorAll('#basemaps button,#maptop button').forEach(b=>b.onclick=()=>setBase(b.dataset.k));

/* ---------------- helpers ---------------- */
const LABELS={name:'Name',type:'Type',levels:'Levels',ward:'Ward',pupils:'Pupils',boys:'Boys',girls:'Girls',teachers:'Staff',drinking_water:'Drinking water',water_available:'Water available',
 flood_effects:'Flood effects on school',mam_rain_effects:'Effects of MAM rains',wash_needs:'Priority WASH needs',camp:'Setting',elev_m:'Elevation (m)',dist_tana_km:'Distance to Tana (km)',
 flooded_2023:'Inside 2023 flood extent',flooded_2024:'Inside 2024 flood extent',nearest_lagha_km:'Nearest lagha (km)',nearest_lagha_hazard:'Nearest lagha hazard',flood_exposure:'Flood exposure',subcounty:'Sub-county (map)',
 kephl_level:'KEPH level',service:'Service',staff:'Staff',patients_per_day:'Patients/day',water_on_site:'Water source distance',rain_effects:'Effects of rains',waterborne_cases:'Water-borne cases reported',setting:'Setting',
 village:'Village',households_served:'Households served',functional:'Functional',depth_m:'Depth (m)',yield_m3h:'Yield (m³/h)',power:'Power',camels_day:'Camels/day',cattle_day:'Cattle/day',shoats_day:'Goats & sheep/day',fails_dry_season:'Fails in dry season',management:'Management',
 subcounty_src:'Sub-county (inventory)',lagha_class:'Lagha class',ff_hazard:'Flash-flood hazard',ff_index:'Hazard index (0–100)',system:'Drainage system',upstream_km2:'Upstream catchment (km²)',strahler:'Stream order',length_km:'Segment length (km)',slope_pct:'Channel slope (%)',near_town:'Nearest town',dist_town_km:'Distance to town (km)',
 site_id:'Site ID',nbs_type:'NBS type',priority:'Priority',relief_m:'Local relief (m)',lulc:'Land cover (2010)',dist_settlement_km:'Distance to settlement (km)',protects_txt:'Protects downstream',runoff_normal_m3:'Runoff potential – normal OND (m³)',runoff_elnino_m3:'Runoff potential – El Niño OND (m³)',design_storage_m3:'Indicative storage (m³)',indicative_cost:'Indicative cost',lon:'Longitude',lat:'Latitude',
 commissioned:'Commissioned',capacity_MW:'Capacity (MW)',storage_MCM:'Storage (million m³)',reservoir_km2:'Reservoir area (km²)',river_km_to_garissa:'River distance to Garissa (km)',travel_time_h_fast:'Travel time – fast (h)',travel_time_h_slow:'Travel time – slow (h)',operator:'Operator',note:'Note',
 km_upstream:'km upstream of Garissa',eta_h_fast:'ETA fast (h, 1.5 m/s)',eta_h_slow:'ETA slow (h, 0.8 m/s)',area_km2:'Area (km²)',flooded_ha_within_1_5km:'Flooded area within 1.5 km (ha)',action:'Recommended action',role:'Role',length_m:'Length (m)',head_diff_m:'Head difference (m)',label:'Dataset',date:'Date',area_ha:'Area (ha)',pop_exposed_worldpop:'Population exposed (WorldPop)',event:'Event',cls:'Class',
 elev_m_:'Elevation',worldpop2019_settled:'Settled population (WorldPop 2019)',schools:'Schools (survey)',health:'Health facilities',water_pans:'Water pans',boreholes:'Boreholes',flood2023_km2:'Flooded Nov 2023 (km²)',flood2023_pct:'% flooded Nov 2023',lagha_km:'Laghas (km)',lagha_vhigh_km:'Very-high-hazard laghas (km)',elev_min:'Elevation min (m)',elev_mean:'Elevation mean (m)',elev_max:'Elevation max (m)',site_ref:'Site ref',elev_m2:'x'};
const HIDE=new Set(['color','geometry','layer','major','id']);
function tbl(p,title,extra=''){let rows='';for(const[k,v]of Object.entries(p)){if(HIDE.has(k)||v===null||v===''||v==='nan'||v===undefined)continue;let val=v;
  if(typeof v==='boolean')val=v?'Yes':'No';else if(typeof v==='number')val=fmt(v,v<10?2:0);
  if(['flood_exposure','ff_hazard','priority','nearest_lagha_hazard'].includes(k))val=NBSOS.pill(v);
  rows+=`<tr><td>${LABELS[k]||k.replace(/_/g,' ')}</td><td>${val}</td></tr>`;}
  return `<h4>${title}</h4>${extra}<table>${rows}</table>`;}
const EXPO={'Very High':'#b5172a','High':'#e76f51','Moderate':'#e9a23b','Low':'#2a9d8f'};
const LCLS={'I – Major lagha (≥2,000 km²)':['#7b2cbf',4.5],'II – Large lagha (500–2,000 km²)':['#e63946',3.4],'III – Medium lagha (100–500 km²)':['#f77f00',2.3],'IV – Minor lagha / gully (15–100 km²)':['#fcbf49',1.3]};
const HZ={'Very High':'#b5172a','High':'#e76f51','Moderate':'#e9c46a','Low':'#8ecae6'};
const NBS={'Flood detention & retention basin (hafir)':['#d62828','🏞'],'Garissa Town flash-flood interception (detention basin + green corridor)':['#9d0208','🏙'],'Sand dam / sub-surface dam':['#bc6c25','🧱'],
 'Off-channel water pan (diversion-fed)':['#0096c7','💧'],'Check dams, gully plugs & re-greening (land restoration)':['#2d6a4f','🌱'],'Flood-spreading bunds & spate irrigation (Zai/half-moons)':['#e9a23b','🌾']};
const pin=(color,glyph,size=22,cls='ico-pin')=>L.divIcon({className:'',html:`<div class="${cls}" style="background:${color};width:${size}px;height:${size}px">${glyph}</div>`,iconSize:[size,size],iconAnchor:[size/2,size/2]});
let lagMode='class';

/* ---------------- layer registry ---------------- */
const G=[
 ['Boundaries & places',[
  {id:'county',n:'Garissa County boundary',f:'county_boundary.geojson',on:1,sw:'linear-gradient(90deg,#e9c46a,#e76f51,#8b3a1e)',mk:d=>{const g=L.featureGroup();
     [['#e9c46a',12,.35],['#f4a261',6,.8],['#8b3a1e',2.5,1]].forEach(([c,w,o],i)=>L.geoJSON(d,{pane:'lines',style:{color:c,weight:w,opacity:o,fill:false,dashArray:i===2?'8 6':null,className:i===0?'glow':''},interactive:i===2,onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Garissa County (KE007)'))}).addTo(g));
     g.addLayer(L.geoJSON(d,{pane:'polys',style:{stroke:false,fillColor:'#e9c46a',fillOpacity:.04},interactive:false}));return g;}},
  {id:'subcounties',n:'Sub-counties (7, county GIS)',f:'subcounties.geojson',on:1,sw:'linear-gradient(90deg,#e76f51,#2a9d8f,#e9c46a,#7b2cbf,#1d6fb8)',mk:d=>L.geoJSON(d,{pane:'polys',style:f=>({color:f.properties.color,weight:2.5,fillColor:f.properties.color,fillOpacity:.13,dashArray:'6 4'}),
     onEachFeature:(f,l)=>{l.bindTooltip(f.properties.name,{permanent:true,direction:'center',className:'lbl'});l.on('click',()=>showSub(f.properties,l));l.on('mouseover',()=>l.setStyle({fillOpacity:.3}));l.on('mouseout',()=>l.setStyle({fillOpacity:.13}));}})},
  {id:'camps',n:'Dadaab refugee camps',f:'refugee_camps.geojson',on:0,sw:'#ff006e',mk:d=>L.geoJSON(d,{pane:'polys',style:{color:'#ff006e',weight:2,fillOpacity:.2},onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,f.properties.name+' camp'))})},
  {id:'towns',n:'Towns & market centres',f:'towns.geojson',on:1,sw:'#ffffff',mk:d=>L.geoJSON(d,{pane:'pts',pointToLayer:(f,ll)=>L.marker(ll,{icon:pin('#15212b','●',14)}).bindTooltip(f.properties.name,{permanent:true,direction:'right',className:'lbl',offset:[6,0]}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,f.properties.name))})}]],
 ['Rivers & laghas',[
  {id:'tana',n:'Tana River main stem',f:'tana_mainstem.geojson',on:1,sw:'#1d6fb8',line:1,mk:d=>L.featureGroup([L.geoJSON(d,{pane:'lines',style:{color:'#90e0ef',weight:9,opacity:.35}}),L.geoJSON(d,{pane:'lines',style:{color:'#1d6fb8',weight:4.5,opacity:1}}),L.geoJSON(d,{pane:'lines',style:{color:'#caf0f8',weight:1.6,className:'flowanim slow'}}).bindPopup('<h4>River Tana</h4>Kenya\'s longest river (~1,000 km). It forms Garissa\'s western boundary. The line is derived from SRTM flow directions, Masinga → Garsen.')])},
  {id:'laghas',n:'Laghas – classified (SRTM network)',f:'laghas_classified.geojson',on:1,sw:'linear-gradient(90deg,#7b2cbf,#e63946,#f77f00,#fcbf49)',line:1,mk:d=>L.geoJSON(d,{pane:'lines',renderer:canvas,style:lagStyle,onEachFeature:(f,l)=>{l.bindPopup(tbl(f.properties,'Lagha '+f.properties.id));l.on('mouseover',()=>l.setStyle({weight:(lagStyle(f).weight||2)+3}));l.on('mouseout',()=>l.setStyle(lagStyle(f)));}})},
  {id:'hydrosheds',n:'HydroSHEDS rivers (WWF/USGS)',f:'rivers_hydrosheds.geojson',on:0,sw:'#48cae4',line:1,mk:d=>L.geoJSON(d,{pane:'lines',style:f=>({color:f.properties.kind.startsWith('Lagha')?'#48cae4':'#0077b6',weight:f.properties.strahler>=4?3:1.6,dashArray:f.properties.kind.startsWith('Lagha')?'5 4':null}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'HydroSHEDS river'))})},
  {id:'townlaghas',n:'Garissa Town laghas & gullies (60 m)',f:'garissa_town_laghas.geojson',on:0,sw:'#ff9f1c',line:1,mk:d=>L.geoJSON(d,{pane:'lines',renderer:canvas,style:f=>({color:f.properties.crosses_hotspot?'#ff4d6d':'#ff9f1c',weight:f.properties.upstream_km2>=15?3.2:f.properties.upstream_km2>=4?2:1,opacity:.9}),onEachFeature:(f,l)=>l.bindPopup(tbl({lagha_class:f.properties.lagha_class,upstream_km2:f.properties.upstream_km2,'crosses mapped flood-affected buildings':f.properties.crosses_hotspot?'Yes':'No'},'Garissa Town drainage line'))})},
  {id:'towncatch',n:'Garissa Town flash-flood catchments',f:'garissa_town_catchments.geojson',on:0,sw:'#ffb703',mk:d=>L.geoJSON(d,{pane:'polys',style:{color:'#ffb703',weight:1.5,fillOpacity:.12,dashArray:'4 4'},onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Catchment of interception site '+f.properties.site_ref))})},
  {id:'contours',n:'Contours (25 m, SRTM)',f:'contours_25m.geojson',on:0,sw:'#8d6e63',line:1,mk:d=>L.geoJSON(d,{pane:'lines',renderer:canvas,style:f=>({color:'#8d6e63',weight:f.properties.major?1.6:.7,opacity:.8}),onEachFeature:(f,l)=>l.bindTooltip(f.properties.elev_m+' m',{sticky:true})})}]],
 ['UNOSAT flood evidence',[
  {id:'f24danger',n:'Flushing Danger Zones (500m Buffer)',f:'flood_2024_town.geojson',on:0,sw:'#ff0000',mk:d=>{try{const b=turf.buffer(d,0.5,{units:'kilometers'});return L.geoJSON(b,{pane:'polys',style:{color:'#ff0000',weight:2,fillColor:'#ff0000',fillOpacity:.4,dashArray:'5 5'},onEachFeature:(f,l)=>l.bindPopup('<h4>Flushing Danger Zone</h4><p>500m buffer around May 2024 flood extent.</p>')});}catch(e){console.error(e);return L.layerGroup();}}},
  {id:'f24town',n:'May 2024 flood – Garissa Town (PlanetScope 05-May)',f:'flood_2024_town.geojson',on:1,sw:'#00b4d8',mk:d=>fl(d,'#00b4d8',.55)},
  {id:'f24tana',n:'Apr 2024 flood – Tana (Sentinel-2 29-Apr)',f:'flood_2024_tana.geojson',on:0,sw:'#0077b6',mk:d=>fl(d,'#0077b6',.5)},
  {id:'f24viirs',n:'Apr 2024 max flood (VIIRS 24–28 Apr)',f:'flood_2024_viirs.geojson',on:0,sw:'#90e0ef',mk:d=>fl(d,'#90e0ef',.45)},
  {id:'f23town',n:'Nov 2023 El Niño flood – Garissa City (S2 26-Nov)',f:'flood_2023_town.geojson',on:0,sw:'#4361ee',mk:d=>fl(d,'#4361ee',.5)},
  {id:'f23dadaab',n:'Nov 2023 El Niño flood – Dadaab (L8/S2)',f:'flood_2023_dadaab.geojson',on:0,sw:'#3a0ca3',mk:d=>fl(d,'#3a0ca3',.45)},
  {id:'f23viirs',n:'Nov 2023 El Niño max flood (VIIRS 24–28 Nov)',f:'flood_2023_viirs.geojson',on:0,sw:'#7209b7',mk:d=>fl(d,'#7209b7',.35)},
  {id:'s24',n:'Flood-affected buildings 2024 (3,377)',f:'structures_affected_2024.geojson',on:0,sw:'#fb5607',mk:d=>L.geoJSON(d,{pane:'pts',pointToLayer:(f,ll)=>L.circleMarker(ll,{renderer:canvas,radius:2.6,color:'#fb5607',weight:0,fillOpacity:.9}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Flood-affected building'))})},
  {id:'s23',n:'Potentially affected buildings Nov 2023 (11,019)',f:'structures_affected_2023.geojson',on:0,sw:'#ff006e',mk:d=>L.geoJSON(d,{pane:'pts',pointToLayer:(f,ll)=>L.circleMarker(ll,{renderer:canvas,radius:2.4,color:'#ff006e',weight:0,fillOpacity:.85}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Potentially flood-affected building'))})}]],
 ['Schools, health & water',[
  {id:'schools',n:'Schools – WASH survey (267)',f:'schools.geojson',on:1,sw:'#3a86ff',mk:d=>clus(d,f=>pin(EXPO[f.properties.flood_exposure]||'#3a86ff','🏫',24),f=>tbl(f.properties,f.properties.name||'School',`<div style="margin-bottom:6px">${NBSOS.pill(f.properties.flood_exposure)} flood exposure</div>`))},
  {id:'health',n:'Health facilities – WASH survey (87)',f:'health_facilities.geojson',on:1,sw:'#e63946',mk:d=>clus(d,f=>pin(EXPO[f.properties.flood_exposure]||'#e63946','✚',24),f=>tbl(f.properties,f.properties.name||'Health facility',`<div style="margin-bottom:6px">${NBSOS.pill(f.properties.flood_exposure)} flood exposure</div>`))},
  {id:'pans',n:'Existing water pans (county inventory)',f:'water_pans.geojson',on:0,sw:'#00b4d8',mk:d=>clus(d,f=>pin('#00b4d8','💧',20),f=>tbl(f.properties,f.properties.name))},
  {id:'boreholes',n:'Boreholes (county survey)',f:'boreholes.geojson',on:0,sw:'#023e8a',mk:d=>clus(d,f=>pin(/yes/i.test(f.properties.functional)?'#023e8a':'#9d0208','⛽',20),f=>tbl(f.properties,'Borehole – '+(f.properties.village||'')))}]],
 ['Nature-based solutions (proposed)',[
  {id:'nbs',n:'NBS candidate sites (76)',f:'nbs_candidate_sites.geojson',on:1,sw:'linear-gradient(90deg,#d62828,#bc6c25,#0096c7,#2d6a4f,#e9a23b)',mk:d=>L.geoJSON(d,{pane:'top',filter:f=>nbsFilter.has(f.properties.nbs_type),pointToLayer:(f,ll)=>{const[c,g]=NBS[f.properties.nbs_type]||['#333','•'];return L.marker(ll,{icon:pin(c,g,30,'ico-nbs')});},
     onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,f.properties.site_id+' · '+f.properties.nbs_type,`<div class="notice" style="margin-bottom:6px">Indicative site from terrain and exposure analysis. Validate with the community, WRA and County Water.</div>`))})},
  {id:'diversions',n:'Indicative diversion channels (48)',f:'nbs_diversion_channels.geojson',on:1,sw:'#00f5d4',line:1,mk:d=>L.featureGroup([L.geoJSON(d,{pane:'lines',style:{color:'#003d3a',weight:6,opacity:.5}}),L.geoJSON(d,{pane:'lines',style:{color:'#00f5d4',weight:3,className:'flowanim'},onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Diversion for '+f.properties.site_id))})])},
  {id:'storage',n:'Storage / spreading areas',f:'nbs_storage_areas.geojson',on:1,sw:'#48cae4',mk:d=>L.geoJSON(d,{pane:'polys',style:{color:'#00f5d4',weight:1.5,fillColor:'#48cae4',fillOpacity:.45},onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Storage / spreading area'))})},
  {id:'riparian',n:'Tana riparian restoration priority',f:'tana_riparian_priority.geojson',on:0,sw:'#2d6a4f',line:1,mk:d=>L.geoJSON(d,{pane:'lines',style:f=>({color:{'Very High':'#1b4332','High':'#40916c','Moderate':'#95d5b2','Low':'#d8f3dc'}[f.properties.priority],weight:9,opacity:.75}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Tana riparian reach'))})}]],
 ['Seven Forks → Garissa',[
  {id:'dams',n:'Seven Forks dams (KenGen)',f:'seven_forks_dams.geojson',on:0,sw:'#7b2cbf',mk:d=>L.geoJSON(d,{pane:'top',pointToLayer:(f,ll)=>L.marker(ll,{icon:pin('#7b2cbf','🏗',28,'ico-nbs')}).bindTooltip(f.properties.name,{permanent:true,direction:'top',className:'lbl dam',offset:[0,-12]}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,f.properties.name))})},
  {id:'flowpath',n:'Flood wave path Masinga → Garissa',f:'tana_flowpath.geojson',on:0,sw:'#4cc9f0',line:1,mk:d=>L.featureGroup([L.geoJSON(d,{pane:'lines',style:{color:'#4cc9f0',weight:8,opacity:.35}}),L.geoJSON(d,{pane:'lines',style:{color:'#f72585',weight:3,className:'flowanim'},onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Spill wave route'))})])},
  {id:'eta',n:'Travel-time markers (every 50 km)',f:'tana_travel_markers.geojson',on:0,sw:'#f72585',mk:d=>L.geoJSON(d,{pane:'top',pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:6,color:'#fff',weight:2,fillColor:'#f72585',fillOpacity:1}).bindTooltip(`${f.properties.km_upstream} km · ${f.properties.eta_h_fast}–${f.properties.eta_h_slow} h`,{permanent:true,direction:'right',className:'lbl'}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'Travel time to Garissa'))})},
  {id:'catch',n:'Upper Tana catchments (SRTM)',f:'upper_tana_catchments.geojson',on:0,sw:'#9d4edd',mk:d=>L.geoJSON(d,{pane:'polys',style:(f)=>({color:'#9d4edd',weight:2,fillOpacity:f.properties.name.startsWith('Masinga')?.18:.08}),onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,f.properties.name))})},
  {id:'fcpts',n:'Forecast watch points',f:'forecast_points.geojson',on:0,sw:'#ffd166',mk:d=>L.geoJSON(d,{pane:'top',pointToLayer:(f,ll)=>L.marker(ll,{icon:pin('#ffd166','☔',24)}),onEachFeature:(f,l)=>{l.bindPopup(`<h4>${f.properties.name}</h4><p>${f.properties.role}</p><div id="fx-${l._leaflet_id}">Loading ECMWF / GFS…</div>`);l.on('popupopen',()=>popFx(f,l));}})}]],
 ['Terrain, land & people (rasters)',[
  {id:'elev',n:'Elevation + hillshade (SRTM)',img:'assets/overlays/elevation_hillshade.webp',on:0,sw:'linear-gradient(90deg,#0b6e4f,#a8d47a,#f1e38b,#c9793a,#f4f1ea)',op:.8},
  {id:'slope',n:'Slope (%)',img:'assets/overlays/slope.webp',on:0,sw:'linear-gradient(90deg,#fff7bc,#fe9929,#993404)',op:.7},
  {id:'lulc',n:'Land use / land cover 2010 (LUC2010)',img:'assets/overlays/lulc_2010.webp',on:0,sw:'linear-gradient(90deg,#a6d96a,#b8a07e,#1b7837,#f781bf)',op:.75},
  {id:'pop',n:'Population density 2019 (WorldPop)',img:'assets/overlays/population_2019.webp',on:0,sw:'linear-gradient(90deg,#ffffcc,#fd8d3c,#800026)',op:.8},
  {id:'worldcover',n:'ESA WorldCover 2021 (10 m, live WMS)',wms:['https://services.terrascope.be/wms/v2',{layers:'WORLDCOVER_2021_MAP',format:'image/png',transparent:true,attribution:'ESA WorldCover 2021 (CC BY 4.0)'}],on:0,sw:'linear-gradient(90deg,#006400,#ffbb22,#ffff4c,#f096ff,#fa0000)',op:.75},
  {id:'hillsh',n:'Esri world hillshade (tiles)',tile:'https://server.arcgisonline.com/ArcGIS/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}',on:0,sw:'linear-gradient(90deg,#333,#eee)',op:.45},
  {id:'imerg',n:'NASA IMERG rain rate (latest, live)',tile:'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/IMERG_Precipitation_Rate/default/default/GoogleMapsCompatible_Level6/{z}/{y}/{x}.png',tileOpt:{maxNativeZoom:6},on:0,sw:'linear-gradient(90deg,#b3e5fc,#0288d1,#7b1fa2,#e91e63)',op:.75}]]];
const REG={};G.forEach(([g,ls])=>ls.forEach(l=>{l.g=g;REG[l.id]=l;}));
let nbsFilter=new Set(Object.keys(NBS));
function fl(d,c,o){return L.geoJSON(d,{pane:'polys',style:{color:c,weight:1,fillColor:c,fillOpacity:o},onEachFeature:(f,l)=>l.bindPopup(tbl(f.properties,'UNOSAT flood extent'))});}
function clus(d,icon,pop){const mc=L.markerClusterGroup({disableClusteringAtZoom:11,maxClusterRadius:40,showCoverageOnHover:false});L.geoJSON(d,{pointToLayer:(f,ll)=>L.marker(ll,{icon:icon(f),pane:'pts'}),onEachFeature:(f,l)=>{l.bindPopup(pop(f));l.bindTooltip(pop(f),{className:'hover-tooltip'});}}).eachLayer(x=>mc.addLayer(x));return mc;}
function lagStyle(f){const p=f.properties;if(lagMode==='hazard')return{color:HZ[p.ff_hazard]||'#8ecae6',weight:({'Very High':3.6,'High':2.6,'Moderate':1.8,'Low':1.1})[p.ff_hazard]||1,opacity:.95};
  const[c,w]=LCLS[p.lagha_class]||['#aaa',1];return{color:c,weight:w,opacity:.95};}
const cache={};const active={};
async function load(id){const L_=REG[id];if(active[id])return active[id];
  let lyr;
  if(L_.img) lyr=L.imageOverlay(L_.img,OB,{opacity:L_.op,pane:'rasters',interactive:false});
  else if(L_.wms) lyr=L.tileLayer.wms(L_.wms[0],{...L_.wms[1],pane:'rasters',opacity:L_.op});
  else if(L_.tile) lyr=L.tileLayer(L_.tile,{pane:'rasters',opacity:L_.op,...(L_.tileOpt||{})});
  else{const d=cache[L_.f]||(cache[L_.f]=await fetch('data/'+L_.f).then(r=>r.json()));L_.count=d.features.length;lyr=L_.mk(d);const n=document.querySelector(`#n-${id}`);if(n)n.textContent=fmt(L_.count);}
  active[id]=lyr;return lyr;}
async function toggle(id,on){const el=document.querySelector(`#cb-${id}`);if(el)el.checked=on;
  if(on){const l=await load(id);l.addTo(map);}else if(active[id])map.removeLayer(active[id]);legend();}
/* ---------------- sidebar ---------------- */
$('#layerlist').innerHTML=G.map(([g,ls])=>`<h3>${g}</h3>`+ls.map(l=>`<label class="lyr"><input type="checkbox" id="cb-${l.id}" data-id="${l.id}"><span class="sw ${l.line?'line':''}" style="background:${l.sw}"></span><span>${l.n}</span><span class="n" id="n-${l.id}"></span>${l.f?`<a class="dl" href="data/${l.f}" download title="Download GeoJSON" onclick="event.stopPropagation()">⬇</a>`:''}</label>`+(l.op!=null?`<input class="opac" type="range" min="0" max="1" step="0.05" value="${l.op}" data-op="${l.id}" title="Opacity">`:'')
  +(l.id==='laghas'?`<div class="btns" style="margin:4px 0 6px 30px"><button class="btn line sm" data-lm="class">Colour by class</button><button class="btn line sm" data-lm="hazard">by hazard</button></div>`:'')
  +(l.id==='nbs'?`<div style="margin:4px 0 6px 30px">${Object.entries(NBS).map(([t,[c,g]])=>`<label class="lyr" style="font-size:.76rem;padding:2px"><input type="checkbox" checked data-nbs="${t}"> <span>${g}</span> ${t}</label>`).join('')}</div>`:'')).join('')).join('');
document.querySelectorAll('#layerlist input[data-id]').forEach(cb=>cb.onchange=()=>toggle(cb.dataset.id,cb.checked));
document.querySelectorAll('input[data-op]').forEach(r=>r.oninput=()=>{const l=active[r.dataset.op];REG[r.dataset.op].op=+r.value;if(l&&l.setOpacity)l.setOpacity(+r.value);});
document.querySelectorAll('[data-lm]').forEach(b=>b.onclick=()=>{lagMode=b.dataset.lm;if(active.laghas)active.laghas.setStyle(lagStyle);legend();});
document.querySelectorAll('[data-nbs]').forEach(cb=>cb.onchange=async()=>{cb.checked?nbsFilter.add(cb.dataset.nbs):nbsFilter.delete(cb.dataset.nbs);if(active.nbs){map.removeLayer(active.nbs);delete active.nbs;}if($('#cb-nbs').checked)await toggle('nbs',true);sim();});
/* ---------------- legend ---------------- */
function legend(){let h='<div style="font-weight:800;font-size:.85rem" onclick="this.parentNode.classList.toggle(\'min\')">Legend ▾</div>';
 if(active.laghas&&map.hasLayer(active.laghas)){h+='<b>Laghas – '+(lagMode==='class'?'class (upstream catchment)':'flash-flood hazard')+'</b>';
   (lagMode==='class'?Object.entries(LCLS).map(([k,[c]])=>[k,c]):Object.entries(HZ)).forEach(([k,c])=>h+=`<div class="row"><span class="legend-dot" style="background:${c};height:4px;width:22px"></span>${k}</div>`);}
 if(active.nbs&&map.hasLayer(active.nbs)){h+='<b>NBS candidate sites</b>';Object.entries(NBS).forEach(([k,[c,g]])=>h+=`<div class="row"><span class="legend-dot" style="background:${c};width:16px;height:16px;text-align:center;font-size:10px">${g}</span>${k}</div>`);}
 if((active.schools&&map.hasLayer(active.schools))||(active.health&&map.hasLayer(active.health))){h+='<b>Schools 🏫 / health ✚ – flood exposure</b>';Object.entries(EXPO).forEach(([k,c])=>h+=`<div class="row"><span class="legend-dot" style="background:${c};border-radius:50%"></span>${k}</div>`);}
 if(active.lulc&&map.hasLayer(active.lulc)&&stats.lulc2010){h+='<b>Land cover 2010</b>';Object.entries(stats.lulc2010).filter(([k,v])=>v.km2>0).forEach(([k,v])=>h+=`<div class="row"><span class="legend-dot" style="background:${v.color}"></span>${k} · ${v.pct}%</div>`);}
 if(active.elev&&map.hasLayer(active.elev))h+=`<b>Elevation (m a.s.l.)</b><div style="height:10px;border-radius:4px;background:linear-gradient(90deg,#0b6e4f,#3aa66a,#a8d47a,#f1e38b,#e7b35a,#c9793a,#9c4a2a)"></div><div class="row" style="justify-content:space-between"><span>4</span><span>250</span><span>500</span></div>`;
 if(active.slope&&map.hasLayer(active.slope))h+=`<b>Slope (%)</b><div style="height:10px;border-radius:4px;background:linear-gradient(90deg,#fff7bc,#fec44f,#fe9929,#d95f0e,#993404)"></div><div class="row" style="justify-content:space-between"><span>0</span><span>1.5</span><span>≥3</span></div>`;
 if(active.pop&&map.hasLayer(active.pop))h+=`<b>People per km² (WorldPop 2019)</b><div style="height:10px;border-radius:4px;background:linear-gradient(90deg,#ffffcc,#fd8d3c,#e31a1c,#800026,#3f007d)"></div><div class="row" style="justify-content:space-between"><span>1</span><span>100</span><span>10,000</span></div>`;
 const fls=['f24town','f24tana','f24viirs','f23town','f23dadaab','f23viirs','s24','s23'].filter(k=>active[k]&&map.hasLayer(active[k]));
 if(fls.length){h+='<b>UNOSAT flood evidence</b>';fls.forEach(k=>h+=`<div class="row"><span class="legend-dot" style="background:${REG[k].sw}"></span>${REG[k].n}</div>`);}
 if(active.riparian&&map.hasLayer(active.riparian)){h+='<b>Tana riparian priority</b>';[['Very High','#1b4332'],['High','#40916c'],['Moderate','#95d5b2'],['Low','#d8f3dc']].forEach(([k,c])=>h+=`<div class="row"><span class="legend-dot" style="background:${c}"></span>${k}</div>`);}
 $('#legend').innerHTML=h;}
/* ---------------- sub-county info ---------------- */
let nbsData=null;
async function showSub(p,l){nbsData=nbsData||await fetch('data/nbs_candidate_sites.geojson').then(r=>r.json());
  const poly=l.feature.geometry;const inside=nbsData.features.filter(f=>pip(f.geometry.coordinates,poly));
  const byType={};inside.forEach(f=>byType[f.properties.nbs_type]=(byType[f.properties.nbs_type]||0)+1);
  const bar=(v,m,c)=>`<div class="progress" style="margin:3px 0 8px"><i style="width:${Math.min(100,v/m*100)}%;background:${c}"></i></div>`;
  $('#infocontent').innerHTML=`<span class="tag" style="--c:${p.color}">Sub-county</span><h3 style="margin:.3em 0">${p.name}</h3>
   <div class="grid g2" style="gap:8px"><div class="kpi" style="--c:${p.color};padding:10px"><div class="v" style="font-size:1.3rem">${fmt(p.area_km2)}</div><div class="l">km²</div></div><div class="kpi" style="--c:#e63946;padding:10px"><div class="v" style="font-size:1.3rem">${fmt(p.flood2023_km2,1)}</div><div class="l">km² flooded Nov 2023</div></div>
   <div class="kpi" style="--c:#7b2cbf;padding:10px"><div class="v" style="font-size:1.3rem">${fmt(p.lagha_km)}</div><div class="l">km of laghas</div></div><div class="kpi" style="--c:#2a9d8f;padding:10px"><div class="v" style="font-size:1.3rem">${inside.length}</div><div class="l">NBS sites proposed</div></div></div>
   <p class="small" style="margin-top:10px"><b>Very-high-hazard laghas:</b> ${fmt(p.lagha_vhigh_km)} km ${bar(p.lagha_vhigh_km,500,'#b5172a')}<b>Share flooded (Nov 2023):</b> ${p.flood2023_pct}% ${bar(p.flood2023_pct,20,'#4361ee')}
   <b>Elevation:</b> ${p.elev_min}–${p.elev_max} m (mean ${p.elev_mean} m)<br><b>Facilities on map:</b> ${p.schools} schools · ${p.health} health · ${p.water_pans} water pans · ${p.boreholes} boreholes<br><b>Settled population (WorldPop 2019):</b> ${fmt(p.worldpop2019_settled)}</p>
   ${Object.keys(byType).length?'<b class="small">NBS sites by type</b><ul class="small">'+Object.entries(byType).map(([k,v])=>`<li>${NBS[k]?.[1]||''} ${k}: <b>${v}</b></li>`).join('')+'</ul>':''}
   <p class="notice">Boundaries come from the county GIS layer (7 sub-counties). Garissa University notes 10 operational sub-counties, so update this when the new boundaries are gazetted.</p>
   <button class="btn cool sm" onclick="NBSOSChat.open('Summarise flood risk and nature-based solutions for ${p.name} sub-county')">🤖 Ask AI about ${p.name}</button>`;
  $('#infobox').classList.add('show');map.fitBounds(l.getBounds(),{padding:[40,40]});}
function pip(pt,geom){const polys=geom.type==='Polygon'?[geom.coordinates]:geom.coordinates;const[x,y]=pt;
  return polys.some(poly=>{let ins=false;const r=poly[0];for(let i=0,j=r.length-1;i<r.length;j=i++){const[xi,yi]=r[i],[xj,yj]=r[j];if(((yi>y)!==(yj>y))&&(x<(xj-xi)*(y-yi)/(yj-yi)+xi))ins=!ins;}return ins;});}
/* ---------------- forecast popups ---------------- */
async function popFx(f,l){const[lo,la]=f.geometry.coordinates;const el=document.getElementById('fx-'+l._leaflet_id);
  try{const d=await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${la}&longitude=${lo}&daily=precipitation_sum&models=ecmwf_ifs025,gfs_seamless&forecast_days=14&timezone=Africa%2FNairobi`).then(r=>r.json());
   const s=(a,n)=>a.slice(0,n).reduce((x,y)=>x+(y||0),0).toFixed(0);const e=d.daily.precipitation_sum_ecmwf_ifs025,g=d.daily.precipitation_sum_gfs_seamless;
   el.innerHTML=`<table><tr><td></td><td><b>ECMWF</b></td><td><b>GFS</b></td></tr><tr><td>Next 7 days</td><td>${s(e,7)} mm</td><td>${s(g,7)} mm</td></tr><tr><td>Next 14 days</td><td>${s(e,14)} mm</td><td>${s(g,14)} mm</td></tr></table><div class="small muted">Open-Meteo · ${new Date().toLocaleString()}</div>`;}
  catch(e){el.textContent='Forecast unavailable offline.';}}
/* ---------------- simulator ---------------- */
async function sim(){nbsData=nbsData||await fetch('data/nbs_candidate_sites.geojson').then(r=>r.json());
  const R=+$('#rain').value,C=+$('#coef').value,cap=+$('#cap').value/100;$('#rainv').textContent=R+' mm';$('#cv').textContent=C.toFixed(2);$('#capv').textContent=Math.round(cap*100)+'%';
  const sites=nbsData.features.filter(f=>nbsFilter.has(f.properties.nbs_type));
  let run=0,capt=0;sites.forEach(f=>{const p=f.properties;const v=p.upstream_km2*1e6*R/1000*C;const mx=+String(p.design_storage_m3).split(/[–-]/).pop().replace(/,/g,'')||0;run+=v;capt+=Math.min(v*cap,mx*2);});
  const people=capt*1000/(20*120);const tlu=capt*1000/(25*120);
  $('#simout').innerHTML=`<b>${sites.length}</b> sites selected<br>Runoff generated upstream (catchments overlap): <b>${fmt(run/1e6,1)} million m³</b><br>Stored or infiltrated by NBS (capped at 2 fills of the design size): <b>${fmt(capt/1e6,2)} million m³</b><br>≈ water for <b>${fmt(people)}</b> people for a 120-day dry season at 20 L/day, or <b>${fmt(tlu)}</b> livestock units at 25 L/day.`;}
['rain','coef','cap'].forEach(i=>$('#'+i).oninput=sim);
/* ---------------- search ---------------- */
let idx=null;$('#search').oninput=async e=>{const q=e.target.value.trim().toLowerCase();const box=$('#searchres');if(q.length<2){box.innerHTML='';return;}
  if(!idx){idx=[];for(const[f,k,lab]of[['schools.geojson','name','🏫'],['health_facilities.geojson','name','✚'],['towns.geojson','name','📍'],['nbs_candidate_sites.geojson','site_id','🌿'],['water_pans.geojson','name','💧']]){const d=cache[f]||(cache[f]=await fetch('data/'+f).then(r=>r.json()));d.features.forEach(x=>idx.push({t:`${lab} ${x.properties[k]}${x.properties.nbs_type?' · '+x.properties.nbs_type:''}`,c:x.geometry.coordinates}));}}
  const r=idx.filter(x=>x.t.toLowerCase().includes(q)).slice(0,12);
  box.innerHTML=r.length?`<ul>${r.map((x,i)=>`<li data-i="${i}">${x.t}</li>`).join('')}</ul>`:'';
  box.querySelectorAll('li').forEach(li=>li.onclick=()=>{const x=r[+li.dataset.i];map.flyTo([x.c[1],x.c[0]],14);L.popup().setLatLng([x.c[1],x.c[0]]).setContent(x.t).openOn(map);box.innerHTML='';});};
/* ---------------- views & tools ---------------- */
const VIEWS={county:[[-2.07,38.6],[1.03,41.6]],town:[[-0.53,39.58],[-0.38,39.74]],dadaab:[[-0.05,40.2],[0.3,40.45]],sevenforks:[[-1.0,37.3],[0.3,40.2]]};
async function applyView(v){map.fitBounds(VIEWS[v]);
  const extra={sevenforks:['dams','flowpath','eta','catch','fcpts','tana'],town:['f24town','townlaghas','towncatch','s24','nbs','diversions','storage'],dadaab:['f23dadaab','camps','s23']}[v]||[];
  for(const id of extra)await toggle(id,true);map.fitBounds(VIEWS[v]);}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>applyView(b.dataset.view));
map.on('mousemove',e=>$('#coords').textContent=`${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)} · z${map.getZoom()}`);
let meas=null;$('#measure').onclick=()=>{if(meas){map.off('click',meas.fn);meas.line.remove();meas=null;$('#measure').textContent='📏 Measure';return;}
  meas={pts:[],line:L.polyline([],{color:'#f72585',weight:3,dashArray:'6 6'}).addTo(map)};$('#measure').textContent='✖ Stop measuring';
  meas.fn=e=>{meas.pts.push(e.latlng);meas.line.setLatLngs(meas.pts);let d=0;for(let i=1;i<meas.pts.length;i++)d+=meas.pts[i-1].distanceTo(meas.pts[i]);meas.line.bindTooltip((d/1000).toFixed(2)+' km',{permanent:true}).openTooltip(e.latlng);};map.on('click',meas.fn);};
$('#locate').onclick=()=>map.locate({setView:true,maxZoom:14});map.on('locationfound',e=>L.circleMarker(e.latlng,{radius:8,color:'#fff',fillColor:'#3a86ff',fillOpacity:1}).addTo(map).bindPopup('You are here').openPopup());
$('#print').onclick=()=>window.print();
$('#share').onclick=()=>{const c=map.getCenter();const on=Object.keys(active).filter(k=>map.hasLayer(active[k]));const u=`${location.origin}${location.pathname}?basemap=${curBaseKey}&view=${c.lat.toFixed(4)},${c.lng.toFixed(4)},${map.getZoom()}&layers=${on.join(',')}`;
  navigator.clipboard?.writeText(u);$('#share').textContent='✅ Link copied';setTimeout(()=>$('#share').textContent='🔗 Copy view link',2000);};
/* ---------------- init ---------------- */
const qs=new URLSearchParams(location.search);
setBase(qs.get('basemap')&&BASE[qs.get('basemap')]?qs.get('basemap'):'hybrid');
const want=qs.get('layers')?qs.get('layers').split(','):Object.values(REG).filter(l=>l.on).map(l=>l.id);
for(const id of want) if(REG[id]) await toggle(id,true);
if(qs.get('view')){const[a,b,z]=qs.get('view').split(',').map(Number);map.setView([a,b],z);}else map.fitBounds(VIEWS.county);
if(qs.get('focus')&&VIEWS[qs.get('focus')])await applyView(qs.get('focus'));
setTimeout(()=>map.invalidateSize(),300);
sim();legend();
document.addEventListener('themechange',e=>{if(e.detail==='dark'&&curBaseKey==='light')setBase('dark');});
})();
