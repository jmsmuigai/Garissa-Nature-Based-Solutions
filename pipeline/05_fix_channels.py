# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as np, geopandas as gpd, rasterio
from shapely.geometry import LineString
A=np.load('acc.npy'); O=np.load('order.npy'); D=np.load('dem120.npy')
with rasterio.open('dem_garissa_120m.tif') as r: T=r.transform
inv=~T; cell=0.0144
g=gpd.read_file('dem_channels.geojson')
ups=[];ords=[];z0=[];z1=[]
for geom in g.geometry:
    co=list(geom.coords); rc=[]
    for x,y in co:
        c,r=inv*(x,y); r,c=int(r),int(c)
        if 0<=r<A.shape[0] and 0<=c<A.shape[1]: rc.append((r,c))
    a=[A[r,c] for r,c in rc]; o=[O[r,c] for r,c in rc]; z=[D[r,c] for r,c in rc]
    ups.append(round(float(max(a))*cell,1)); ords.append(int(max(o))); z0.append(float(z[0])); z1.append(float(z[-2] if len(z)>1 else z[-1]))
g['upstream_km2']=ups; g['strahler']=ords; g['z_start']=z0; g['z_end']=z1
g['length_km']=g.to_crs(32737).length/1000
g['slope_pct']=((g.z_start-g.z_end)/(g.length_km*1000)*100).clip(lower=0).round(3)
cty=gpd.read_file('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/county.geojson')
aoi=cty.to_crs(32737).buffer(3000).to_crs(4326).iloc[0]
g=g[g.intersects(aoi)].copy(); g['geometry']=g.intersection(aoi)
g=g[~g.is_empty]
print(len(g), g.strahler.value_counts().sort_index().to_dict()); print(g.upstream_km2.describe())
g.to_file('dem_channels_fixed.geojson',driver='GeoJSON')
