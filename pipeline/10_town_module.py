# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as _np
if not hasattr(_np,"in1d"): _np.in1d=_np.isin
import numpy as np, json, rasterio, geopandas as gpd, pandas as pd, warnings
from pysheds.grid import Grid
from shapely.geometry import shape, Point, LineString
from shapely.ops import unary_union
warnings.filterwarnings('ignore')
OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; UTM=32737
# 60 m DEM subset around Garissa town
import rasterio.windows as rw
with rasterio.open('dem_garissa_60m.tif') as r:
    w=rw.from_bounds(39.50,-0.70,39.95,-0.25,r.transform).round_offsets().round_lengths(); a=r.read(1,window=w); t=r.window_transform(w); p=r.profile
p.update(width=a.shape[1],height=a.shape[0],transform=t)
with rasterio.open('dem_town60.tif','w',**p) as d: d.write(a,1)
g=Grid.from_raster('dem_town60.tif'); dem=g.read_raster('dem_town60.tif')
inf=g.resolve_flats(g.fill_depressions(g.fill_pits(dem))); fd=g.flowdir(inf); acc=g.accumulation(fd)
cell=0.0036; thr=int(1.0/cell)
net=g.extract_river_network(fd, acc>thr)
lines=gpd.GeoDataFrame(geometry=[LineString(f['geometry']['coordinates']) for f in net['features'] if len(f['geometry']['coordinates'])>1],crs=4326)
Au=np.asarray(acc); T=g.affine; inv=~T
lines['upstream_km2']=[round(float(max(Au[int((inv*xy)[1]),int((inv*xy)[0])] for xy in list(l.coords)[:-1]))*cell,1) for l in lines.geometry]
hr=gpd.read_file(OUT+'rivers_hydrosheds.geojson').to_crs(UTM); tana=unary_union(hr[hr.kind.str.startswith('Tana')].geometry)
lines=lines.to_crs(UTM); lines=lines[lines.geometry.distance(tana)>300]
s23=gpd.read_file(OUT+'structures_affected_2023.geojson').to_crs(UTM); s24=gpd.read_file(OUT+'structures_affected_2024.geojson').to_crs(UTM)
town_hot=unary_union(list(s23.buffer(60))+list(s24.buffer(60)))
center=gpd.GeoSeries([Point(39.646,-0.4536)],crs=4326).to_crs(UTM).iloc[0]
urban=center.buffer(4500)
lines['in_town']=lines.intersects(urban)
lines['crosses_hotspot']=lines.intersects(town_hot)
lines=lines.to_crs(4326)
lines['lagha_class']=np.where(lines.upstream_km2>=15,'Town lagha – main (≥15 km²)',np.where(lines.upstream_km2>=4,'Town lagha – secondary (4–15 km²)','Urban storm-water gully (1–4 km²)'))
lines.to_file(OUT+'garissa_town_laghas.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
print('town lines',len(lines), lines.lagha_class.value_counts().to_dict())
# candidate interception points: on lines, 3–9 km from centre, draining INTO the hotspot within 10 km downstream
F=np.asarray(fd); off={64:(-1,0),128:(-1,1),1:(0,1),2:(1,1),4:(1,0),8:(1,-1),16:(0,-1),32:(-1,-1)}
import pyproj; tr=pyproj.Transformer.from_crs(4326,UTM,always_xy=True)
cands=[]
lu=lines.to_crs(UTM)
for l,up in zip(lu.geometry,lines.upstream_km2):
    if up<3: continue
    n=max(1,int(l.length//400))
    for i in range(n):
        p=l.interpolate((i+.5)/n,normalized=True); dc=p.distance(center)
        if not(2500<dc<9500): continue
        if town_hot.buffer(300).contains(p): continue
        lon,lat=pyproj.Transformer.from_crs(UTM,4326,always_xy=True).transform(p.x,p.y)
        c,r=inv*(lon,lat); r,c=int(r),int(c); hits=0; path=[]
        rr,cc=r,c
        for k in range(200):
            d=F[rr,cc]
            if d not in off: break
            rr+=off[d][0]; cc+=off[d][1]
            if not(0<=rr<F.shape[0] and 0<=cc<F.shape[1]): break
            x,y=T*(cc+.5,rr+.5); path.append(tr.transform(x,y))
        if len(path)>2:
            pl=LineString(path).buffer(250)
            hits=int(s23.within(pl).sum()+s24.within(pl).sum())
        up_here=float(Au[r,c]*cell)
        cands.append(dict(geometry=p,upstream_km2=round(up_here,1),hits=hits,dist_centre_km=round(dc/1000,2),lon=lon,lat=lat,r=r,c=c))
C=gpd.GeoDataFrame(cands,crs=UTM); C=C[C.hits>20]
C['score']=np.log10(C.hits)+np.log10(C.upstream_km2+1)
keep=[]
for i,row in C.sort_values('score',ascending=False).iterrows():
    if all(row.geometry.distance(k.geometry)>1800 for k in keep): keep.append(row)
    if len(keep)>=8: break
K=gpd.GeoDataFrame(keep,crs=UTM).reset_index(drop=True)
print(K[['upstream_km2','hits','dist_centre_km']])
# catchments
cat=[]
for i,row in K.iterrows():
    gg=Grid.from_raster('dem_town60.tif')
    cm=gg.catchment(x=row.lon,y=row.lat,fdir=fd,xytype='coordinate',snap='center')
    gg.clip_to(cm); poly=unary_union([shape(s) for s,v in gg.polygonize() if v])
    cat.append(dict(site_ref=f'GT-{i+1:02d}',area_km2=round(gpd.GeoSeries([poly],crs=4326).to_crs(UTM).area.iloc[0]/1e6,1),geometry=poly.simplify(0.0005)))
Cg=gpd.GeoDataFrame(cat,crs=4326); Cg.to_file(OUT+'garissa_town_catchments.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
K.to_crs(4326).drop(columns=['r','c']).to_file('town_sites.geojson',driver='GeoJSON')
print(Cg[['site_ref','area_km2']])
