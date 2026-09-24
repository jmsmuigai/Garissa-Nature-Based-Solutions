# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
"""Garissa NBSOS – spatial data pipeline (cloud build). Mirrors NBSOS/pipeline/build_nbsos_layers.py"""
import numpy as _np
if not hasattr(_np,"in1d"): _np.in1d=_np.isin
import json, numpy as np, pandas as pd, geopandas as gpd, rasterio, warnings, math
from rasterio.mask import mask as rmask
from rasterio.features import geometry_mask
from shapely.geometry import Point, LineString, mapping, box
from shapely.ops import unary_union
warnings.filterwarnings('ignore')
U='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/'; H='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/pipeline/work/hdx/'; OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'
UTM=32737
def save(g,name,prec=5):
    g=g.copy()
    if g.crs is None or g.crs.to_epsg()!=4326: g=g.to_crs(4326)
    g.to_file(OUT+name,driver='GeoJSON',COORDINATE_PRECISION=prec)
    import os; print(f'  {name}: {len(g)} feats, {os.path.getsize(OUT+name)/1e3:.0f} KB')
stats={}
# ---------------- boundaries
cty=gpd.read_file(U+'county.geojson').to_crs(4326)[['ADM1_EN','ADM1_PCODE','geometry']]
cty_u=cty.to_crs(UTM); CT=cty.geometry.iloc[0]
aoi=cty_u.buffer(5000).to_crs(4326).iloc[0]
stats['county_area_km2']=round(cty_u.area.iloc[0]/1e6)
sub=gpd.read_file(U+'OUTPUT/garissa_subcounties.geojson').to_crs(4326)
sub['name']=sub.sub_county.str.replace(' Sub County','').replace({'Garissa':'Garissa Township'})
sub['area_km2']=(sub.to_crs(UTM).area/1e6).round(0)
# ---------------- population (WorldPop 2019, census-adjusted)
def popsum(geoms):
    with rasterio.open(U+'Pop Census 2019/ken_ppp_2019_adjtocensus_u16bit_v2.tif') as r:
        out=[]
        for g in geoms:
            try:
                a,_=rmask(r,[mapping(g)],crop=True,nodata=65535); a=a.astype(float); a[a==65535]=0; out.append(float(a.sum()))
            except Exception: out.append(0.0)
        return out
stats['county_pop_worldpop2019']=round(popsum([CT])[0])
sub['pop2019']=[round(v) for v in popsum(sub.geometry)]
# ---------------- floods (UNOSAT / UNITAR)
def rd(p): return gpd.read_file(p).to_crs(4326)
F={}
d24=H+'FL2024/FL20240426KEN_SHP/'; d23=H+'FL20231124KEN_SHP/FL20231124KEN_SHP/'
F['flood_2024_town']=(rd(d24+'PL_20240505_FloodExtent_Garissa.shp'),'UNOSAT PlanetScope 05 May 2024 – Garissa Town','2024-05-05')
F['flood_2024_tana']=(gpd.clip(rd(d24+'S2_20240429_FloodExtent_AlongTanaRiver_GalanaRiver.shp'),aoi),'UNOSAT Sentinel-2 29 Apr 2024 – Tana River','2024-04-29')
F['flood_2024_viirs']=(gpd.clip(rd(d24+'VIIRS_20240424_20240428_MaximumFloodWaterExtent_Kenya.shp'),aoi),'UNOSAT/NOAA VIIRS max flood 24–28 Apr 2024','2024-04-28')
F['flood_2023_town']=(rd(d23+'S2_20231126_FloodExtent_GarissaCity.shp'),'UNOSAT Sentinel-2 26 Nov 2023 – Garissa City (El Niño)','2023-11-26')
F['flood_2023_dadaab']=(rd(d23+'LS8_20231121_S2_20231126_FloodExtent_Dadaab.shp'),'UNOSAT Landsat-8/Sentinel-2 21–26 Nov 2023 – Dadaab (El Niño)','2023-11-26')
F['flood_2023_viirs']=(gpd.clip(rd(d23+'VIIRS_20231124_20231128_MaximumFloodWaterExtent_KEN.shp'),aoi),'UNOSAT/NOAA VIIRS max flood 24–28 Nov 2023 (El Niño)','2023-11-28')
fstats={}
for k,(g,label,date) in F.items():
    g=g[['geometry']].copy(); g=g.explode(index_parts=False)
    gu=g.to_crs(UTM); gu['a']=gu.area; gu=gu[gu.a>400]  # drop <0.04 ha slivers
    tol=3 if 'town' in k or 'dadaab' in k else 25
    gu['geometry']=gu.simplify(tol)
    g=gu.to_crs(4326); dis=unary_union(g.geometry)
    area=gpd.GeoSeries([dis],crs=4326).to_crs(UTM).area.iloc[0]/1e4
    incty=gpd.GeoSeries([dis.intersection(CT)],crs=4326).to_crs(UTM).area.iloc[0]/1e4
    pop=popsum([dis.intersection(CT)])[0] if not dis.intersection(CT).is_empty else 0
    fstats[k]=dict(label=label,date=date,area_ha=round(area),area_in_county_ha=round(incty),pop_exposed=round(pop))
    out=gpd.GeoDataFrame({'layer':[k],'label':[label],'date':[date],'area_ha':[round(area)],'pop_exposed_worldpop':[round(pop)]},geometry=[dis],crs=4326)
    save(out,k+'.geojson')
stats['floods']=fstats
# structures
s24=rd(d24+'PL_20240505_AffectedStructure_Garissa.shp'); s24=s24[['geometry']].assign(event='May 2024 (PlanetScope 05-May-2024)',cls='Flood-affected structure')
s23a=rd(d23+'S2_20231126_DamageAssessment_GarissaCity.shp'); s23b=rd(d23+'S2_20231126_DamageAssessment_Dadaab.shp')
stats['structures']={'garissa_city_2023_analysed':len(s23a),'garissa_city_2023_affected':int((s23a.Main_Damag==13).sum()),
   'dadaab_2023_analysed':len(s23b),'dadaab_2023_affected':int((s23b.Main_Damag==13).sum()),'garissa_town_2024_affected':len(s24),
   'garissa_town_2024_possible_S2':len(rd(d24+'S2_20240429_PotentiallyAffectedStructure_Garissa.shp'))}
s23=pd.concat([s23a[s23a.Main_Damag==13],s23b[s23b.Main_Damag==13]])[['geometry']].assign(event='Nov 2023 El Niño (Sentinel-2 26-Nov-2023)',cls='Potentially flood-affected structure')
save(gpd.GeoDataFrame(s24,crs=4326),'structures_affected_2024.geojson',5)
save(gpd.GeoDataFrame(s23,crs=4326),'structures_affected_2023.geojson',5)
allstruct=pd.concat([s23a,s23b])[['geometry']].to_crs(UTM)  # all mapped buildings (for exposure)
print(stats['structures'])
# ---------------- HydroSHEDS rivers
hr=gpd.read_file(U+'OUTPUT/rivers.geojson').to_crs(4326)
hr['Strahler']=hr.Strahler.astype(int)
hr['kind']=np.where((hr.SUB_NAME=='Tana')&(hr.Regime=='P'),'Tana River (perennial)',np.where(hr.Regime=='P','Perennial reach','Lagha (intermittent)'))
hr['system']=hr.SUB_NAME.replace({'Lak Dera 2':'Lagh Dera system','Lak Dera 1':'Lagh Dera system','Kenyan north east coast':'North-East coastal drainage','Tana':'Tana basin'})
save(hr[['kind','system','Strahler','Regime','geometry']].rename(columns={'Strahler':'strahler'}),'rivers_hydrosheds.geojson',5)
tana=hr[hr.kind=='Tana River (perennial)']; tana_u=unary_union(tana.to_crs(UTM).geometry)
# ---------------- DEM-derived lagha network
ch=gpd.read_file('dem_channels_fixed.geojson').to_crs(UTM)
ch['dist_tana']=ch.geometry.distance(tana_u)
ch['is_tana']=(ch.dist_tana<1500)&(ch.upstream_km2>3000)
hr_u=hr.to_crs(UTM)
j=gpd.sjoin_nearest(ch[['geometry']],hr_u[['system','geometry']],max_distance=4000,how='left')
j=j[~j.index.duplicated()]; ch['system']=j['system'].fillna('Local ephemeral drainage')
# exposure: structures & towns within 2 km of each segment
towns=gpd.read_file(U+'OUTPUT/towns.geojson').to_crs(4326); towns=towns[towns.within(aoi)]
towns=towns.drop_duplicates('TOWN_NAME')
stats['towns']=len(towns)
sch=gpd.read_file(U+'OUTPUT/garissa_schools.geojson').to_crs(4326)
hf=gpd.read_file(U+'OUTPUT/garissa_health_facilities.geojson').to_crs(4326)
assets=pd.concat([allstruct.assign(w=1), sch.to_crs(UTM)[['geometry']].assign(w=50), hf.to_crs(UTM)[['geometry']].assign(w=80), towns.to_crs(UTM)[['geometry']].assign(w=200)])
buf=ch.copy(); buf['geometry']=ch.buffer(2000)
jj=gpd.sjoin(assets,buf[['geometry']],predicate='within'); expo=jj.groupby('index_right').w.sum()
ch['exposure']=expo.reindex(ch.index).fillna(0)
v23=F['flood_2023_viirs'][0].to_crs(UTM); v23u=unary_union(v23.geometry.buffer(0))
ch['flooded_2023']=ch.intersects(v23u)
def cls(a):
    if a>=2000: return 'I – Major lagha (≥2,000 km²)'
    if a>=500: return 'II – Large lagha (500–2,000 km²)'
    if a>=100: return 'III – Medium lagha (100–500 km²)'
    return 'IV – Minor lagha / gully (15–100 km²)'
ch['lagha_class']=[('Tana River (perennial)' if t else cls(a)) for t,a in zip(ch.is_tana,ch.upstream_km2)]
# flash-flood hazard index 0-100
la=np.log10(ch.upstream_km2.clip(lower=15)); sl=ch.slope_pct.clip(0,1.5)
ex=np.log10(ch.exposure+1)
idx=35*(la-la.min())/(la.max()-la.min()) + 20*sl/1.5 + 35*ex/ex.max() + 10*ch.flooded_2023.astype(int)
ch['ff_index']=idx.round(1)
q=ch.loc[~ch.is_tana,'ff_index'].quantile([.5,.75,.9]).values
ch['ff_hazard']=pd.cut(ch.ff_index,[-1,q[0],q[1],q[2],101],labels=['Low','Moderate','High','Very High']).astype(str)
ch.loc[ch.is_tana,'ff_hazard']='Riverine (Tana)'
# nearest town name
nt=gpd.sjoin_nearest(ch[['geometry']],towns.to_crs(UTM)[['TOWN_NAME','geometry']],how='left',distance_col='d_town')
nt=nt[~nt.index.duplicated()]; ch['near_town']=nt.TOWN_NAME; ch['dist_town_km']=(nt.d_town/1000).round(1)
ch['id']=['LG-%04d'%i for i in range(len(ch))]
keep=['id','lagha_class','ff_hazard','ff_index','system','upstream_km2','strahler','length_km','slope_pct','near_town','dist_town_km','flooded_2023','geometry']
ch['length_km']=ch.length_km.round(2)
lag=ch[keep].to_crs(4326); lag['geometry']=lag.simplify(0.0004)
save(lag,'laghas_classified.geojson',5)
stats['laghas']={'segments':int((~ch.is_tana).sum()),'length_km':round(ch.loc[~ch.is_tana,'length_km'].sum()),
  'by_class_km':ch[~ch.is_tana].groupby('lagha_class').length_km.sum().round(0).to_dict(),
  'by_hazard_km':ch[~ch.is_tana].groupby('ff_hazard').length_km.sum().round(0).to_dict()}
print(stats['laghas'])
ch.to_file('ch_full.gpkg',driver='GPKG')
towns.to_file('towns.gpkg',driver='GPKG')
json.dump(stats,open('stats_part1.json','w'),indent=1,default=str)
sub.to_file('sub.gpkg',driver='GPKG')
