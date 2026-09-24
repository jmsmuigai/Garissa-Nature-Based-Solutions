# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as _np
if not hasattr(_np,"in1d"): _np.in1d=_np.isin
import numpy as np, rasterio, geopandas as gpd, json
from rasterio.windows import from_bounds
from affine import Affine
from pysheds.grid import Grid
from shapely.geometry import LineString
src='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/Kenya_SRTM30meters/Kenya_SRTM30meters.tif.ovr'
T0=Affine(0.0002777778*2,0,33.9097222222,0,-0.0002777778*2,4.6338888889)
with rasterio.open(src) as r:
    w=from_bounds(36.4,-2.6,40.8,0.6,transform=T0).round_offsets().round_lengths(); a=r.read(1,window=w).astype('float32'); t=rasterio.windows.transform(w,T0)
st=4; h,wd=(a.shape[0]//st)*st,(a.shape[1]//st)*st; a=a[:h,:wd].reshape(h//st,st,wd//st,st).mean(axis=(1,3)); t=t*Affine.scale(st)
a[a<-100]=-9999
with rasterio.open('dem_tana_big.tif','w',driver='GTiff',height=a.shape[0],width=a.shape[1],count=1,dtype='float32',crs='EPSG:4326',transform=t,nodata=-9999) as d: d.write(a,1)
g=Grid.from_raster('dem_tana_big.tif'); dem=g.read_raster('dem_tana_big.tif')
fd=g.flowdir(g.resolve_flats(g.fill_depressions(g.fill_pits(dem)))); acc=g.accumulation(fd)
x,y=g.snap_to_mask(acc>2000,(37.595,-0.8906))
F=np.asarray(fd); T=g.affine; inv=~T; off={64:(-1,0),128:(-1,1),1:(0,1),2:(1,1),4:(1,0),8:(1,-1),16:(0,-1),32:(-1,-1)}
c,r=inv*(x,y); r,c=int(r),int(c); pts=[]
while True:
    lon,lat=T*(c+.5,r+.5); pts.append((lon,lat))
    if lat<-2.35: break
    d=F[r,c]
    if d not in off: break
    r+=off[d][0]; c+=off[d][1]
    if not(0<=r<F.shape[0] and 0<=c<F.shape[1]): break
ls=LineString(pts); print(len(pts),pts[-1])
gu=gpd.GeoSeries([ls],crs=4326).to_crs(32737).simplify(150)
gpd.GeoDataFrame([{'name':'Tana River main stem (SRTM-derived, Masinga → Garsen)','geometry':gu.iloc[0]}],crs=32737).to_crs(4326).to_file('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/tana_mainstem.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
print('km',gu.length.iloc[0]/1000)
