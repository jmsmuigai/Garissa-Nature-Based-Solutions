# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as _np
if not hasattr(_np,"in1d"): _np.in1d=_np.isin
import numpy as np, json, rasterio
from pysheds.grid import Grid
from shapely.geometry import LineString, shape, mapping, Point
from shapely.ops import unary_union
import geopandas as gpd
grid=Grid.from_raster('dem_uppertana_240m.tif'); dem=grid.read_raster('dem_uppertana_240m.tif')
pit=grid.fill_pits(dem); fl=grid.fill_depressions(pit); inf=grid.resolve_flats(fl)
fdir=grid.flowdir(inf); acc=grid.accumulation(fdir)
dams={'Masinga':(37.595,-0.8906),'Kamburu':(37.6906,-0.8153),'Gitaru':(37.7467,-0.7967),'Kindaruma':(37.813,-0.81),'Kiambere':(37.9214,-0.6436)}
snapped={}
for n,(x,y) in dams.items():
    sx,sy=grid.snap_to_mask(acc>2000,(x,y)); snapped[n]=(float(sx),float(sy)); print(n,(x,y),'->',(sx,sy))
# catchment above Kiambere (whole Seven Forks cascade)
x,y=snapped['Kiambere']; c=grid.catchment(x=x,y=y,fdir=fdir,xytype='coordinate')
grid.clip_to(c); shapes=grid.polygonize()
polys=[shape(s) for s,v in shapes if v]; catch=unary_union(polys).simplify(0.004)
area=gpd.GeoSeries([catch],crs=4326).to_crs(32737).area.iloc[0]/1e6
print('Upper Tana catchment above Kiambere km2',round(area))
x,y=snapped['Masinga']; grid2=Grid.from_raster('dem_uppertana_240m.tif')
c2=grid2.catchment(x=x,y=y,fdir=fdir,xytype='coordinate'); grid2.clip_to(c2)
catch2=unary_union([shape(s) for s,v in grid2.polygonize() if v]).simplify(0.004)
print('above Masinga km2', round(gpd.GeoSeries([catch2],crs=4326).to_crs(32737).area.iloc[0]/1e6))
# flow path Kiambere -> Garissa using D8
grid3=Grid.from_raster('dem_uppertana_240m.tif')
dirmap=(64,128,1,2,4,8,16,32); off={64:(-1,0),128:(-1,1),1:(0,1),2:(1,1),4:(1,0),8:(1,-1),16:(0,-1),32:(-1,-1)}
T=grid3.affine; inv=~T
def trace(x,y,stop_lon=39.9,maxn=100000):
    c,r=inv*(x,y); r,c=int(r),int(c); pts=[]
    F=np.asarray(fdir); 
    for i in range(maxn):
        lon,lat=T*(c+0.5,r+0.5); pts.append((lon,lat))
        if lon>=stop_lon: break
        d=F[r,c]
        if d not in off: break
        dr,dc=off[d]; r+=dr; c+=dc
        if r<0 or c<0 or r>=F.shape[0] or c>=F.shape[1]: break
    return pts
full=trace(*snapped['Masinga'],stop_lon=39.70)
ls=LineString(full); L=gpd.GeoSeries([ls],crs=4326).to_crs(32737).length.iloc[0]/1000
print('Masinga->end pts',len(full),'end',full[-1],'km',round(L))
# cumulative distances to Garissa (39.646,-0.4536)
g=gpd.GeoSeries([ls],crs=4326).to_crs(32737).iloc[0]
gar=gpd.GeoSeries([Point(39.646,-0.4536)],crs=4326).to_crs(32737).iloc[0]
print('dist Masinga->Garissa along river km', round(g.project(gar)/1000), 'offset m', round(g.distance(gar)))
dd={}
for n,p in snapped.items():
    pp=gpd.GeoSeries([Point(p)],crs=4326).to_crs(32737).iloc[0]; dd[n]=round((g.project(gar)-g.project(pp))/1000)
print(dd)
json.dump({'catch_kiambere':mapping(catch),'catch_masinga':mapping(catch2),'tana_path':mapping(ls),'snapped':snapped,'dist_to_garissa_km':dd,'area_kiambere':area},open('tana_hydro.json','w'))
