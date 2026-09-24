# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import geopandas as gpd, pandas as pd, numpy as np, json, rasterio
from shapely.geometry import Point, LineString
OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; UTM=32737
K=gpd.read_file('town_sites.geojson'); P=gpd.read_file(OUT+'nbs_candidate_sites.geojson')
dem=rasterio.open('dem_town60.tif'); Z=dem.read(1); T=dem.transform; inv=~T
rows=[];div=[];bas=[]
center=Point(39.646,-0.4536)
for i,r in K.iterrows():
    sid=f'NBS-{len(P)+i+1:03d}'
    rows.append(dict(site_id=sid,nbs_type='Garissa Town flash-flood interception (detention basin + green corridor)',priority='Very High',system='Garissa Town laghas → Tana',
      lagha_class='Town lagha – main (≥15 km²)' if r.upstream_km2>=15 else 'Town lagha – secondary (4–15 km²)',ff_hazard='Very High',near_town='Garissa',
      upstream_km2=r.upstream_km2,relief_m=None,elev_m=float(list(dem.sample([(r.lon,r.lat)]))[0][0]),lulc='Peri-urban shrubland',dist_settlement_km=r.dist_centre_km,
      protects_txt=f'{int(r.hits):,} UNOSAT-mapped flood-affected structures downstream (2023+2024)',
      runoff_normal_m3=round(r.upstream_km2*1e6*0.15*0.12,-3),runoff_elnino_m3=round(r.upstream_km2*1e6*0.35*0.12,-3),
      design_storage_m3='30,000–250,000',indicative_cost='KES 10–45 M',lon=round(r.lon,5),lat=round(r.lat,5),geometry=Point(r.lon,r.lat)))
    c,rr=inv*(r.lon,r.lat); rr,c=int(rr),int(c); z0=Z[rr,c]; best=None
    for dr in range(-25,26):
        for dc in range(-25,26):
            d=np.hypot(dr,dc)*60
            if not(400<=d<=1500): continue
            y,x=rr+dr,c+dc; lon,lat=T*(x+.5,y+.5)
            if Point(lon,lat).distance(center)<Point(r.lon,r.lat).distance(center): continue  # away from town
            dz=Z[y,x]-z0
            if dz>1.0: continue
            sc=dz+d/1500
            if best is None or sc<best[0]: best=(sc,lon,lat,dz,d)
    if best:
        _,lon,lat,dz,d=best
        div.append(dict(site_id=sid,nbs_type=rows[-1]['nbs_type'],length_m=round(d),head_diff_m=round(float(-dz),2),note='Divert peak flash flow away from town into detention/infiltration basin; release slowly; plant Prosopis-free native trees (Acacia, Salvadora, Hyphaene) along corridor',geometry=LineString([(r.lon,r.lat),(lon,lat)])))
        bas.append(dict(site_id=sid,nbs_type=rows[-1]['nbs_type'],geometry=gpd.GeoSeries([Point(lon,lat)],crs=4326).to_crs(UTM).buffer(200).to_crs(4326).iloc[0]))
N=gpd.GeoDataFrame(rows,crs=4326); P=pd.concat([P,N],ignore_index=True)
P.to_file(OUT+'nbs_candidate_sites.geojson',driver='GeoJSON',COORDINATE_PRECISION=5); P.drop(columns='geometry').to_csv(OUT+'nbs_candidate_sites.csv',index=False)
D=pd.concat([gpd.read_file(OUT+'nbs_diversion_channels.geojson'),gpd.GeoDataFrame(div,crs=4326)]); D.to_file(OUT+'nbs_diversion_channels.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
B=pd.concat([gpd.read_file(OUT+'nbs_storage_areas.geojson'),gpd.GeoDataFrame(bas,crs=4326)]); B.to_file(OUT+'nbs_storage_areas.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
s=json.load(open('stats_part4.json'))
s['nbs']={'sites':len(P),'by_type':P.nbs_type.value_counts().to_dict(),'by_priority':P.priority.value_counts().to_dict(),'runoff_normal_m3':float(P.runoff_normal_m3.sum()),
 'runoff_elnino_m3':float(P.runoff_elnino_m3.sum()),'diversions':len(D),'diversion_km':round(D.to_crs(UTM).length.sum()/1000,1)}
json.dump(s,open('stats_part4.json','w'),indent=1); print(s['nbs'])
