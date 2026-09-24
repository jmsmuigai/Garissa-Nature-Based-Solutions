# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
# Step 1: DEM crop for Garissa + upper Tana region from SRTM overview (≈60 m)
import rasterio, numpy as np
from rasterio.windows import from_bounds
from affine import Affine
src='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/Kenya_SRTM30meters/Kenya_SRTM30meters.tif.ovr'
T=Affine(0.0002777778*2,0,33.9097222222,0,-0.0002777778*2,4.6338888889)
def crop(bounds, out, step=1):
    with rasterio.open(src) as r:
        w=from_bounds(*bounds, transform=T).round_offsets().round_lengths()
        a=r.read(1, window=w).astype('float32')
        t=rasterio.windows.transform(w,T)
    if step>1:
        h,wd=(a.shape[0]//step)*step,(a.shape[1]//step)*step
        a=a[:h,:wd].reshape(h//step,step,wd//step,step).mean(axis=(1,3)); t=t*Affine.scale(step)
    a[a< -100]=np.nan
    prof=dict(driver='GTiff',height=a.shape[0],width=a.shape[1],count=1,dtype='float32',crs='EPSG:4326',transform=t,nodata=-9999,compress='deflate')
    with rasterio.open(out,'w',**prof) as d: d.write(np.nan_to_num(a,nan=-9999),1)
    print(out,a.shape,np.nanmin(a),np.nanmax(a))
crop((38.55,-2.1,41.65,1.1),'dem_garissa_60m.tif')           # county AOI
crop((36.4,-1.6,40.2,0.6),'dem_uppertana_240m.tif',step=4)     # Seven Forks → Garissa corridor
