# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as _np
if not hasattr(_np,"in1d"): _np.in1d=_np.isin
import numpy as np, json, rasterio, geopandas as gpd, pandas as pd
from rasterio.enums import Resampling
from pysheds.grid import Grid
from shapely.geometry import shape, mapping, LineString
# downsample to 120 m
with rasterio.open('dem_garissa_60m.tif') as r:
    a=r.read(1, out_shape=(r.height//2, r.width//2), resampling=Resampling.average); t=r.transform*r.transform.scale(2,2); prof=r.profile
prof.update(height=a.shape[0],width=a.shape[1],transform=t)
a[a<-100]=-9999
with rasterio.open('dem_garissa_120m.tif','w',**prof) as d: d.write(a,1)
grid=Grid.from_raster('dem_garissa_120m.tif'); dem=grid.read_raster('dem_garissa_120m.tif')
inf=grid.resolve_flats(grid.fill_depressions(grid.fill_pits(dem)))
fdir=grid.flowdir(inf); acc=grid.accumulation(fdir)
cell_km2=(120*120)/1e6*0.9999
np.save('acc.npy',np.asarray(acc)); np.save('fdir.npy',np.asarray(fdir)); np.save('dem120.npy',np.asarray(inf))
thr=int(15/cell_km2)   # channels draining >=15 km2
mask=acc>thr
order=grid.stream_order(fdir, mask)
np.save('order.npy',np.asarray(order))
net=grid.extract_river_network(fdir, mask)
feats=[]
T=grid.affine; inv=~T
A=np.asarray(acc); O=np.asarray(order); D=np.asarray(inf)
for f in net['features']:
    co=f['geometry']['coordinates']
    if len(co)<2: continue
    c0,r0=inv*co[0]; c1,r1=inv*co[-1]
    r0,c0,r1,c1=[int(v) for v in (r0,c0,r1,c1)]
    try:
        up=A[r1,c1]*cell_km2; so=int(O[r1,c1]); z0=float(D[r0,c0]); z1=float(D[r1,c1])
    except IndexError: continue
    feats.append({'geometry':LineString(co),'upstream_km2':round(float(up),1),'strahler':so,'z_start':round(z0,1),'z_end':round(z1,1)})
g=gpd.GeoDataFrame(feats,crs=4326)
g['length_km']=g.to_crs(32737).length/1000
g['slope_pct']=((g.z_start-g.z_end)/(g.length_km*1000)*100).clip(lower=0).round(3)
g.to_file('dem_channels.geojson',driver='GeoJSON')
print(len(g), g.strahler.value_counts().to_dict(), g.upstream_km2.describe())
