# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as np, json, rasterio, geopandas as gpd, pandas as pd, warnings
from shapely.geometry import Point, LineString, mapping
from shapely.ops import unary_union
warnings.filterwarnings('ignore')
U='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/'; OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; UTM=32737
stats=json.load(open('stats_part3.json'))
cty=gpd.read_file(U+'county.geojson').to_crs(UTM); CTU=cty.geometry.iloc[0]
A=np.load('acc.npy'); FD=np.load('fdir.npy'); Z=np.load('dem120.npy')
with rasterio.open('dem_garissa_120m.tif') as r: T=r.transform
inv=~T; CELL=0.0144
off={64:(-1,0),128:(-1,1),1:(0,1),2:(1,1),4:(1,0),8:(1,-1),16:(0,-1),32:(-1,-1)}
lc_src=rasterio.open(U+'OUTPUT/Clipped Land Use.tif')
LC={1:'Urban',2:'Forest',3:'Water',4:'Bare land',5:'Mangrove',6:'Shrubland',7:'Grassland',8:'Agriculture',9:'Savannah',10:'Wetland'}
ch=gpd.read_file('ch_full.gpkg'); L=ch[(ch.lagha_class!='Tana River (perennial)')].copy()
# assets for downstream protection
s23=gpd.read_file(OUT+'structures_affected_2023.geojson').to_crs(UTM)
S=gpd.read_file(OUT+'schools.geojson').to_crs(UTM); H=gpd.read_file(OUT+'health_facilities.geojson').to_crs(UTM)
Tn=gpd.read_file(OUT+'towns.geojson').to_crs(UTM); CP=gpd.read_file(OUT+'refugee_camps.geojson').to_crs(UTM)
WP=gpd.read_file(OUT+'water_pans.geojson').to_crs(UTM)
F23=unary_union([gpd.read_file(OUT+f).to_crs(UTM).geometry.iloc[0] for f in ['flood_2023_viirs.geojson','flood_2023_town.geojson','flood_2023_dadaab.geojson']])
settle=unary_union(list(Tn.buffer(1500))+list(CP.geometry.buffer(500)))
from shapely.strtree import STRtree
asset_pts=pd.concat([s23[['geometry']].assign(w=1,k='structure'),S[['geometry']].assign(w=40,k='school'),H[['geometry']].assign(w=60,k='health'),Tn[['geometry']].assign(w=300,k='town')])
tree=STRtree(list(asset_pts.geometry)); W=asset_pts.w.values; K=asset_pts.k.values
to_u=lambda x,y: gpd.GeoSeries([Point(x,y)],crs=4326).to_crs(UTM).iloc[0]
import pyproj
tr=pyproj.Transformer.from_crs(4326,UTM,always_xy=True); tri=pyproj.Transformer.from_crs(UTM,4326,always_xy=True)
def downstream(r,c,km=25):
    pts=[]; n=int(km*1000/120)
    for i in range(n):
        d=FD[r,c]
        if d not in off: break
        dr,dc=off[d]; r+=dr; c+=dc
        if not(0<=r<FD.shape[0] and 0<=c<FD.shape[1]): break
        pts.append(T*(c+0.5,r+0.5))
    return pts
cands=[]
for _,seg in L.iterrows():
    g=seg.geometry; n=max(1,int(g.length//1500))
    for i in range(n):
        p=g.interpolate((i+0.5)/n,normalized=True)
        if not CTU.contains(p): continue
        lon,lat=tri.transform(p.x,p.y); c,r=inv*(lon,lat); r,c=int(r),int(c)
        if not(2<r<A.shape[0]-3 and 2<c<A.shape[1]-3): continue
        up=A[r,c]*CELL
        if up<15: continue
        win=Z[r-2:r+3,c-2:c+3]; relief=float(win.max()-win.min())
        ds=downstream(r,c,25)
        prot=0; kinds={}
        if len(ds)>2:
            dline=LineString([tr.transform(x,y) for x,y in ds]).buffer(700)
            idx=tree.query(dline,predicate='contains') if hasattr(tree,'query') else []
            prot=float(W[idx].sum()); 
            for k in K[idx]: kinds[k]=kinds.get(k,0)+1
        d_set=p.distance(settle)
        v=list(lc_src.sample([pyproj.Transformer.from_crs(4326,21037,always_xy=True).transform(lon,lat)]))[0][0]
        cands.append(dict(geometry=p,lon=lon,lat=lat,upstream_km2=round(up,1),slope_pct=round(seg.slope_pct,3),relief_m=round(relief,1),
            elev_m=round(float(Z[r,c]),1),protect_score=prot,protects=kinds,dist_settlement_km=round(d_set/1000,2),lulc=LC.get(int(v),'n/a'),
            in_flood2023=F23.contains(p),seg_id=seg.id,lagha_class=seg.lagha_class,ff_hazard=seg.ff_hazard,system=seg.system,near_town=seg.near_town,r=r,c=c))
C=gpd.GeoDataFrame(cands,crs=UTM); print('candidates',len(C))
C['dist_pan_km']=[p.distance(WP.unary_union)/1000 for p in C.geometry]
def pick(df,score,n,mind):
    df=df.sort_values(score,ascending=False); keep=[]
    for i,row in df.iterrows():
        if all(row.geometry.distance(k.geometry)>mind for k in keep): keep.append(row)
        if len(keep)>=n: break
    return gpd.GeoDataFrame(keep,crs=UTM)
picked=[]
# 1 Detention / retention basins protecting towns & camps (flash-flood interception)
d=C[(C.protect_score>=150)&(C.upstream_km2.between(20,3000))&(C.dist_settlement_km.between(0.8,20))&(~C.in_flood2023)].copy()
d['score']=np.log10(d.protect_score)*2+np.log10(d.upstream_km2)-d.dist_settlement_km/20
picked.append(pick(d,'score',14,5000).assign(nbs_type='Flood detention & retention basin (hafir)'))
# 2 Sand dams: small-medium laghas, some relief, near communities
d=C[C.upstream_km2.between(15,400)&(C.relief_m>=1.0)&C.dist_settlement_km.between(1,25)&(~C.in_flood2023)].copy()
d['score']=d.relief_m/3+ (1-abs(np.log10(d.upstream_km2)-1.8)) - d.dist_settlement_km/25
picked.append(pick(d,'score',16,8000).assign(nbs_type='Sand dam / sub-surface dam'))
# 3 Off-channel water pans fed by diversion: flat, pastoral land, far from existing pans (fill the gaps)
d=C[C.upstream_km2.between(30,2000)&(C.relief_m<2)&C.lulc.isin(['Shrubland','Savannah','Grassland','Bare land'])&(C.dist_pan_km>8)&(~C.in_flood2023)].copy()
d['score']=np.log10(d.upstream_km2)+d.dist_pan_km/15
picked.append(pick(d,'score',16,15000).assign(nbs_type='Off-channel water pan (diversion-fed)'))
# 4 Check dams, gully plugs & re-greening on degraded minor laghas
d=C[C.upstream_km2.between(15,120)&C.lulc.isin(['Bare land','Shrubland','Grassland'])&(C.relief_m>=1.5)].copy()
d['score']=d.relief_m+ (d.lulc=='Bare land')*3
picked.append(pick(d,'score',12,10000).assign(nbs_type='Check dams, gully plugs & re-greening (land restoration)'))
# 5 Flood-spreading / spate irrigation bunds on large laghas & floodplains near farms / Tana
d=C[C.upstream_km2.between(300,30000)&(C.relief_m<3)&(C.dist_settlement_km<30)].copy()
d['score']=np.log10(d.upstream_km2)+ d.in_flood2023*1.5 + d.lulc.isin(['Agriculture','Grassland']).astype(int)
picked.append(pick(d,'score',10,12000).assign(nbs_type='Flood-spreading bunds & spate irrigation (Zai/half-moons)'))
P=pd.concat(picked); P=gpd.GeoDataFrame(P,crs=UTM)
# indicative sizing — OND runoff harvest potential (normal OND ≈ 150 mm; El Niño OND 2023-type ≈ 350 mm; C=0.08)
P['runoff_normal_m3']=(P.upstream_km2*1e6*0.150*0.08).round(-3)
P['runoff_elnino_m3']=(P.upstream_km2*1e6*0.350*0.08).round(-3)
design={'Flood detention & retention basin (hafir)':(50000,150000,'KES 12–40 M'),'Sand dam / sub-surface dam':(3000,15000,'KES 3–8 M'),
 'Off-channel water pan (diversion-fed)':(10000,50000,'KES 4–15 M'),'Check dams, gully plugs & re-greening (land restoration)':(500,3000,'KES 0.3–1.5 M'),
 'Flood-spreading bunds & spate irrigation (Zai/half-moons)':(20000,100000,'KES 2–10 M')}
P['design_storage_m3']=[f"{design[t][0]:,}–{design[t][1]:,}" for t in P.nbs_type]
P['indicative_cost']=[design[t][2] for t in P.nbs_type]
P['protects_txt']=[', '.join(f'{v} {k}{"s" if v>1 else ""}' for k,v in d.items()) if d else '—' for d in P.protects]
P=P.reset_index(drop=True); P['site_id']=[f'NBS-{i+1:03d}' for i in range(len(P))]
# priority
P['priority']=pd.cut(P.protect_score.rank(pct=True)*0.6+P.upstream_km2.rank(pct=True)*0.4,[0,.4,.75,1.01],labels=['Medium','High','Very High']).astype(str)
# diversions: for basins/pans/spreading -> find lateral low cell 600-2500 m away, off-channel, not closer to settlement
div=[]; basins=[]
for i,row in P.iterrows():
    if row.nbs_type.startswith(('Sand','Check')): continue
    r,c=int(row.r),int(row.c); z0=Z[r,c]; best=None
    for dr in range(-21,22):
        for dc in range(-21,22):
            dist=np.hypot(dr,dc)*120
            if not(600<=dist<=2500): continue
            rr,cc=r+dr,c+dc
            if not(0<=rr<Z.shape[0] and 0<=cc<Z.shape[1]): continue
            if A[rr,cc]*CELL>5: continue  # off-channel
            dz=Z[rr,cc]-z0
            if dz>1.5: continue
            lon,lat=T*(cc+0.5,rr+0.5); pu=Point(tr.transform(lon,lat))
            if pu.distance(settle)<row.geometry.distance(settle)-200: continue  # don't divert toward settlements
            sc=dz+dist/2500
            if best is None or sc<best[0]: best=(sc,lon,lat,dz,dist)
    if best:
        _,lon,lat,dz,dist=best
        div.append(dict(site_id=row.site_id,nbs_type=row.nbs_type,length_m=round(dist),head_diff_m=round(float(-dz),2),
            note='Indicative gravity diversion: low weir/gabion off-take + earth canal lined with vetiver/grass to storage or spreading area',
            geometry=LineString([(row.lon,row.lat),(lon,lat)])))
        basins.append(dict(site_id=row.site_id,nbs_type=row.nbs_type,geometry=Point(tr.transform(lon,lat)).buffer(150 if 'pan' in row.nbs_type else 300)))
D=gpd.GeoDataFrame(div,crs=4326); B=gpd.GeoDataFrame(basins,crs=UTM).to_crs(4326)
out=P.to_crs(4326)
cols=['site_id','nbs_type','priority','system','lagha_class','ff_hazard','near_town','upstream_km2','relief_m','elev_m','lulc','dist_settlement_km','protects_txt','runoff_normal_m3','runoff_elnino_m3','design_storage_m3','indicative_cost','lon','lat','geometry']
out['lon']=out.geometry.x.round(5); out['lat']=out.geometry.y.round(5)
out[cols].to_file(OUT+'nbs_candidate_sites.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
D.to_file(OUT+'nbs_diversion_channels.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
B.to_file(OUT+'nbs_storage_areas.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
out[cols].drop(columns='geometry').to_csv(OUT+'nbs_candidate_sites.csv',index=False)
stats['nbs']={'sites':len(out),'by_type':out.nbs_type.value_counts().to_dict(),'by_priority':out.priority.value_counts().to_dict(),
  'runoff_normal_m3':float(out.runoff_normal_m3.sum()),'runoff_elnino_m3':float(out.runoff_elnino_m3.sum()),'diversions':len(D),'diversion_km':round(D.to_crs(UTM).length.sum()/1000,1)}
json.dump(stats,open('stats_part4.json','w'),indent=1)
print(stats['nbs']); print(out[['site_id','nbs_type','near_town','upstream_km2','protects_txt']].head(20).to_string())
