# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as _np
if not hasattr(_np,"in1d"): _np.in1d=_np.isin
import json, numpy as np, pandas as pd, geopandas as gpd, rasterio, warnings
from shapely.ops import unary_union
warnings.filterwarnings('ignore')
U='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/'; OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; UTM=32737
stats=json.load(open('stats_part1.json'))
def save(g,name,prec=5):
    g=g.to_crs(4326); g.to_file(OUT+name,driver='GeoJSON',COORDINATE_PRECISION=prec)
    import os; print(f'  {name}: {len(g)} feats, {os.path.getsize(OUT+name)/1e3:.0f} KB')
cty=gpd.read_file(U+'county.geojson').to_crs(4326); CT=cty.geometry.iloc[0]
sub=gpd.read_file('sub.gpkg'); ch=gpd.read_file('ch_full.gpkg'); towns=gpd.read_file('towns.gpkg')
fl=lambda k: unary_union(gpd.read_file(OUT+k+'.geojson').to_crs(UTM).geometry)
F23=unary_union([fl('flood_2023_viirs'),fl('flood_2023_town'),fl('flood_2023_dadaab')])
F24=unary_union([fl('flood_2024_viirs'),fl('flood_2024_town'),fl('flood_2024_tana')])
TANA=gpd.read_file(OUT+'tana_mainstem.geojson').to_crs(UTM).geometry.iloc[0]
L=ch[ch.lagha_class!='Tana River (perennial)'].copy()
dem=rasterio.open('dem_garissa_60m.tif')
def enrich(g):
    gu=g.to_crs(UTM)
    g['elev_m']=[round(float(v[0])) for v in dem.sample([(p.x,p.y) for p in g.geometry])]
    g['dist_tana_km']=(gu.distance(TANA)/1000).round(2)
    g['flooded_2023']=gu.intersects(F23); g['flooded_2024']=gu.intersects(F24)
    nl=gpd.sjoin_nearest(gu[['geometry']],L[['ff_hazard','lagha_class','geometry']],how='left',distance_col='d')
    nl=nl[~nl.index.duplicated()]
    g['nearest_lagha_km']=(nl.d/1000).round(2); g['nearest_lagha_hazard']=nl.ff_hazard
    def ex(r):
        if r.flooded_2023 or r.flooded_2024: return 'Very High'
        if r.dist_tana_km<2 or (r.nearest_lagha_km<0.5 and r.nearest_lagha_hazard in('Very High','High')): return 'High'
        if r.dist_tana_km<5 or r.nearest_lagha_km<1.5: return 'Moderate'
        return 'Low'
    g['flood_exposure']=g.apply(ex,axis=1)
    sj=gpd.sjoin(g[['geometry']],sub[['name','geometry']],how='left'); sj=sj[~sj.index.duplicated()]; g['subcounty']=sj['name']
    return g
# schools
s=gpd.read_file(U+'OUTPUT/garissa_schools.geojson').to_crs(4326)
S=gpd.GeoDataFrame({'name':s.school_nam.str.strip().str.title(),'type':s.school_typ,'levels':s.school_lev,'ward':s.ward.str.title(),
 'pupils':s.Total_chil,'boys':s.num_childb,'girls':s.num_chilgi,'teachers':s.Total_staf,'drinking_water':s.drinking_w,
 'water_available':s.water_avai,'flood_effects':s.effects_fl,'mam_rain_effects':s.march_may_,'wash_needs':s.wash_needs.str.replace('wataer','water'),
 'camp':s.camp.fillna('Host community')},geometry=s.geometry,crs=4326)
S=enrich(S); save(S,'schools.geojson')
# health
h=gpd.read_file(U+'OUTPUT/garissa_health_facilities.geojson').to_crs(4326)
nm=h.name_healt.fillna(h.health_fac).str.strip()
Hh=gpd.GeoDataFrame({'name':nm,'kephl_level':h.level_heal.str.title(),'service':h.type_healt,'ward':h.ward.astype(str).str.title(),
 'staff':h.total_num_,'patients_per_day':h.total_pati,'water_on_site':h.main_drink,'water_available':h.water_avai,
 'rain_effects':h.effect_rai,'waterborne_cases':h.waterborne,'setting':h.area,'camp':h.camp.fillna('Host community')},geometry=h.geometry,crs=4326)
Hh=enrich(Hh); save(Hh,'health_facilities.geojson')
# water pans (county inventory, 325)
wp=pd.read_excel(U+'WATER DATA/Garissa_county_water_pans_updated_xlx.xlsx')
wp=wp.dropna(subset=['xcoord','ycoord'])
W=gpd.GeoDataFrame({'name':wp.Name.astype(str).str.title(),'subcounty_src':wp['Sub-county'],'ward':wp.ward.astype(str).str.title()},geometry=gpd.points_from_xy(wp.xcoord,wp.ycoord),crs=4326)
W=W[W.within(CT.buffer(0.05))]; W=enrich(W); save(W,'water_pans.geojson')
# boreholes (county WASH/borehole survey 2020/22) – contacts removed
b=pd.read_csv(U+'WATER DATA/Merged 201022 WP-Final.csv',encoding='latin1')
b['Latitude']=pd.to_numeric(b.Latitude,errors='coerce'); b['Longitude']=pd.to_numeric(b.Longitude,errors='coerce'); b=b.dropna(subset=['Latitude','Longitude'])
cols={'Village':'village','Ward':'ward','RuralUrban':'setting','Totalnumberofhouseholdscurrentlyservedfromthescheme':'households_served',
 'Isthewaterschemecurrentlyfunctional':'functional','Boreholeorwelldepthmeters':'depth_m','Productionofsystemyieldordischargemeterscubedhour':'yield_m3h',
 'TypeofPower':'power','Estimatednumberofcamelsusingschemeperday':'camels_day','Estimatednumberofcattleusingschemeperday':'cattle_day',
 'Estimatednumberofgoatssheepusingwaterpointperday':'shoats_day','Isthisaseasonalwaterschemethatcommonlyfailsinthedryseason':'fails_dry_season','Managementbody':'management'}
B=gpd.GeoDataFrame(b[list(cols)].rename(columns=cols),geometry=gpd.points_from_xy(b.Longitude,b.Latitude),crs=4326)
B=B[B.within(CT.buffer(0.05))]; B=enrich(B); save(B,'boreholes.geojson')
# towns
T=towns[['TOWN_NAME','TOWN_TYPE','geometry']].rename(columns={'TOWN_NAME':'name','TOWN_TYPE':'type'}); T=T[T.within(CT.buffer(0.02))]
T=enrich(T); save(T,'towns.geojson')
# camps
cp=gpd.read_file(U+'OUTPUT/idp_camps.geojson').to_crs(4326); cp=cp[cp.intersects(CT.buffer(0.05))]
cp=cp[['Name','geometry']].rename(columns={'Name':'name'}); cp['area_km2']=(cp.to_crs(UTM).area/1e6).round(2)
cp['pop_worldpop']=0; save(cp,'refugee_camps.geojson')
# exposure stats
for nm_,g in [('schools',S),('health',Hh),('water_pans',W),('boreholes',B)]:
    stats.setdefault('exposure',{})[nm_]={'total':len(g),**g.flood_exposure.value_counts().to_dict(),'flooded_2023':int(g.flooded_2023.sum()),'flooded_2024':int(g.flooded_2024.sum())}
stats['boreholes_functional']=B.functional.value_counts().to_dict()
# subcounty stats
su=sub.to_crs(UTM)
def cnt(g):
    j=gpd.sjoin(g.to_crs(UTM)[['geometry']],su[['geometry']],predicate='within'); return j.index_right.value_counts()
sub['schools']=cnt(S).reindex(sub.index).fillna(0).astype(int); sub['health']=cnt(Hh).reindex(sub.index).fillna(0).astype(int)
sub['water_pans']=cnt(W).reindex(sub.index).fillna(0).astype(int); sub['boreholes']=cnt(B).reindex(sub.index).fillna(0).astype(int)
sub['flood2023_km2']=[round(g.intersection(F23).area/1e6,1) for g in su.geometry]
sub['flood2023_pct']=(sub.flood2023_km2/sub.area_km2*100).round(2)
Lu=L.copy()
sub['lagha_km']=[round(Lu.geometry.intersection(g).length.sum()/1000) for g in su.geometry]
sub['lagha_vhigh_km']=[round(Lu[Lu.ff_hazard=='Very High'].geometry.intersection(g).length.sum()/1000) for g in su.geometry]
with rasterio.open('dem_garissa_60m.tif') as r:
    from rasterio.mask import mask as rm
    em=[]
    for g in sub.geometry:
        a,_=rm(r,[g.__geo_interface__],crop=True,nodata=-9999); a=a[a>-100]; em.append((round(float(a.min())),round(float(a.mean())),round(float(a.max()))))
sub['elev_min'],sub['elev_mean'],sub['elev_max']=zip(*em)
sub.to_file('sub.gpkg',driver='GPKG')
json.dump(stats,open('stats_part2.json','w'),indent=1,default=int)
print(sub.drop(columns='geometry').to_string()); print(json.dumps(stats['exposure']))
