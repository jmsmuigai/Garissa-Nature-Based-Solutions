# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import geopandas as gpd, pandas as pd, json, numpy as np
from shapely.geometry import shape, Point, LineString, mapping
from shapely.ops import unary_union, substring
OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; UTM=32737; U='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/'
h=json.load(open('tana_hydro.json')); s=json.load(open('stats_part4.json'))
dams=[('Masinga',1981,40,1560,120,'Largest reservoir; main flood-regulating store of the cascade. Spills when level exceeds full supply level ≈1,056.5 m a.s.l.'),
 ('Kamburu',1974,94,150,None,'Receives Masinga releases; small storage – spills quickly once Masinga spills.'),
 ('Gitaru',1978,225,20,None,'Largest power output; very small storage – run-of-river behaviour during high flows.'),
 ('Kindaruma',1968,72,12,None,'Oldest dam in cascade; minimal storage.'),
 ('Kiambere',1988,168,585,None,'Last dam in cascade; spills directly to lower Tana (Garissa, Hola, Garsen).')]
rows=[]
for n,y,mw,st,ar,note in dams:
    x,yy=h['snapped'][n]
    rows.append(dict(name=f'{n} Dam',commissioned=y,capacity_MW=mw,storage_MCM=st,reservoir_km2=ar,river_km_to_garissa=h['dist_to_garissa_km'][n],
      travel_time_h_fast=round(h['dist_to_garissa_km'][n]*1000/1.5/3600),travel_time_h_slow=round(h['dist_to_garissa_km'][n]*1000/0.8/3600),
      operator='KenGen',note=note,geometry=Point(x,yy)))
D=gpd.GeoDataFrame(rows,crs=4326); D.to_file(OUT+'seven_forks_dams.geojson',driver='GeoJSON')
tp=shape(h['tana_path']); tu=gpd.GeoSeries([tp],crs=4326).to_crs(UTM).iloc[0]
gar=gpd.GeoSeries([Point(39.646,-0.4536)],crs=4326).to_crs(UTM).iloc[0]; Lg=tu.project(gar)
# cut the path at Garissa, smooth
tu2=substring(tu,0,Lg).simplify(300)
path=gpd.GeoDataFrame([dict(name='Tana River flow path: Masinga → Garissa (SRTM D8-derived)',length_km=round(tu2.length/1000),geometry=tu2)],crs=UTM).to_crs(4326)
path.to_file(OUT+'tana_flowpath.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
# distance markers every 50 km measured upstream from Garissa
mk=[]
for km in range(0,int(Lg/1000)+1,50):
    p=tu2.interpolate(tu2.length-km*1000)
    mk.append(dict(km_upstream=km,eta_h_fast=round(km*1000/1.5/3600),eta_h_slow=round(km*1000/0.8/3600),geometry=p))
gpd.GeoDataFrame(mk,crs=UTM).to_crs(4326).to_file(OUT+'tana_travel_markers.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
cat=gpd.GeoDataFrame([dict(name='Upper Tana catchment above Kiambere (Seven Forks cascade)',area_km2=round(h['area_kiambere']),geometry=shape(h['catch_kiambere'])),
  dict(name='Masinga Reservoir catchment',area_km2=round(gpd.GeoSeries([shape(h['catch_masinga'])],crs=4326).to_crs(UTM).area.iloc[0]/1e6),geometry=shape(h['catch_masinga']))],crs=4326)
cat.to_file(OUT+'upper_tana_catchments.geojson',driver='GeoJSON',COORDINATE_PRECISION=4)
kp=[('Mt Kenya (Chogoria)',37.55,-0.25,'Upper Tana water tower – ECMWF signals up to ~300 mm'),('Aberdares (Kinangop)',36.70,-0.60,'Sagana/Chania/Thika headwaters'),
    ('Nyambene Hills',37.95,0.25,'Northern Tana tributaries'),('Masinga Reservoir',37.55,-0.85,'Main cascade store'),('Garissa Town',39.646,-0.4536,'Downstream impact point'),
    ('Dadaab',40.31,0.06,'Refugee complex – pluvial flooding'),('Masalani (Ijara)',40.12,-1.70,'Southern Garissa – Tana-Ijara'),('Modogashe',39.66,0.83,'Lagh Dera / Lagdera'),
    ('Hulugho',41.01,-1.15,'Border sub-county'),('Bura (Fafi)',39.96,-1.10,'Fafi – Tana riverine'),('Balambala',39.35,0.15,'Balambala – Tana riverine')]
gpd.GeoDataFrame([dict(name=n,role=r,geometry=Point(x,y)) for n,x,y,r in kp],crs=4326).to_file(OUT+'forecast_points.geojson',driver='GeoJSON')
# Tana riparian restoration priority
cty=gpd.read_file(U+'county.geojson').to_crs(UTM); T=gpd.read_file(OUT+'tana_mainstem.geojson').to_crs(UTM).geometry.iloc[0].intersection(cty.geometry.iloc[0].buffer(4000))
from shapely.ops import linemerge
T=linemerge(T) if T.geom_type=='MultiLineString' else T
parts=list(T.geoms) if T.geom_type=='MultiLineString' else [T]
F=unary_union([gpd.read_file(OUT+f).to_crs(UTM).geometry.iloc[0] for f in ['flood_2024_tana.geojson','flood_2024_town.geojson','flood_2023_town.geojson','flood_2024_viirs.geojson']])
seg=[]
for pt in parts:
    for a in np.arange(0,pt.length,2000):
        sg=substring(pt,a,min(a+2000,pt.length));
        if sg.length<200: continue
        fa=sg.buffer(1500).intersection(F).area/1e4
        seg.append(dict(flooded_ha_within_1_5km=round(fa,1),geometry=sg))
R=gpd.GeoDataFrame(seg,crs=UTM)
R['priority']=pd.cut(R.flooded_ha_within_1_5km,[-1,5,50,150,1e9],labels=['Low','Moderate','High','Very High']).astype(str)
R['action']=R.priority.map({'Very High':'Riverbank protection: bamboo/vetiver + indigenous riparian forest (30 m+), breach closure with live fascines','High':'Riparian reforestation & farm-edge bunds','Moderate':'Protect existing riparian forest; control Prosopis','Low':'Protect & monitor'})
R.to_crs(4326).to_file(OUT+'tana_riparian_priority.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
s['tana_riparian']=R.groupby('priority').geometry.apply(lambda g: round(g.length.sum()/1000)).to_dict()
s['seven_forks']={'catchment_kiambere_km2':round(h['area_kiambere']),'masinga_catchment_km2':int(cat.area_km2.iloc[1]),'masinga_to_garissa_km':int(path.length_km.iloc[0]),'dist':h['dist_to_garissa_km']}
json.dump(s,open('stats_part5.json','w'),indent=1); print(s['tana_riparian'], s['seven_forks'])
