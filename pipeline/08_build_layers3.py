# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
import numpy as np, json, rasterio, geopandas as gpd, warnings
from rasterio.warp import reproject, Resampling, calculate_default_transform
from rasterio.features import geometry_mask
from PIL import Image
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
warnings.filterwarnings('ignore')
U='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/'; OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; OV='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/assets/overlays/'
cty=gpd.read_file(U+'county.geojson').to_crs(4326); CT=cty.geometry.iloc[0]
stats=json.load(open('stats_part2.json'))
xmin,ymin,xmax,ymax=[round(v,4) for v in CT.buffer(0.03).bounds]
bounds=[[ymin,xmin],[ymax,xmax]]
W=2200; Hh=int(W*(ymax-ymin)/(xmax-xmin))
from affine import Affine
T=Affine((xmax-xmin)/W,0,xmin,0,-(ymax-ymin)/Hh,ymax)
inside=~geometry_mask([CT.buffer(0.005)],(Hh,W),T)
def warp(src_path,resamp=Resampling.bilinear,band=1,nod=None):
    with rasterio.open(src_path) as s:
        dst=np.full((Hh,W),np.nan,dtype='float32')
        reproject(rasterio.band(s,band),dst,src_transform=s.transform,src_crs=s.crs,dst_transform=T,dst_crs='EPSG:4326',resampling=resamp,src_nodata=s.nodata if nod is None else nod,dst_nodata=np.nan)
    return dst
# ---- elevation / hillshade
z=warp('dem_garissa_60m.tif'); z[z<-100]=np.nan
dx=(xmax-xmin)/W*111320; dy=(ymax-ymin)/Hh*110574
gy,gx=np.gradient(np.nan_to_num(z,nan=np.nanmean(z)),dy,dx)
slope=np.degrees(np.arctan(np.hypot(gx,gy))); aspect=np.arctan2(-gx,gy)
az,alt=np.radians(315),np.radians(45)
hs=np.sin(alt)*np.cos(np.radians(slope)*8)+np.cos(alt)*np.sin(np.radians(slope)*8)*np.cos(az-aspect)
hs=np.clip(hs,0,1)
cm=LinearSegmentedColormap.from_list('hyp',['#0b6e4f','#3aa66a','#a8d47a','#f1e38b','#e7b35a','#c9793a','#9c4a2a','#f4f1ea'])
zn=(z-4)/(500-4); rgb=cm(np.clip(zn,0,1))[:,:,:3]
shade=0.55+0.45*hs[:,:,None]; img=(np.clip(rgb*shade,0,1)*255).astype('uint8')
alpha=np.where(inside&~np.isnan(z),235,0).astype('uint8')
Image.fromarray(np.dstack([img,alpha])).save(OV+'elevation_hillshade.png',optimize=True)
# pure hillshade (for multiply blending)
hsimg=(np.clip(hs,0,1)*255).astype('uint8'); Image.fromarray(np.dstack([hsimg,hsimg,hsimg,np.where(inside,170,0).astype('uint8')])).save(OV+'hillshade.png',optimize=True)
# slope percent classes
sp=np.tan(np.radians(slope))*100
scm=LinearSegmentedColormap.from_list('s',['#fff7bc','#fec44f','#fe9929','#d95f0e','#993404'])
simg=(scm(np.clip(sp/3,0,1))*255).astype('uint8'); simg[:,:,3]=np.where(inside,220,0)
Image.fromarray(simg).save(OV+'slope.png',optimize=True)
stats['elevation']={'min':int(np.nanmin(z[inside])),'max':int(np.nanmax(z[inside])),'mean':int(np.nanmean(z[inside]))}
# contours (25 m) -> geojson
fig=plt.figure(); X=np.linspace(xmin,xmax,W); Y=np.linspace(ymax,ymin,Hh)
zs=np.where(inside,z,np.nan)
cs=plt.contour(X[::3],Y[::3],zs[::3,::3],levels=np.arange(25,500,25))
from shapely.geometry import LineString
feats=[]
for lev,segs in zip(cs.levels,cs.allsegs):
    for sgm in segs:
        if len(sgm)>8:
            ls=LineString(sgm).simplify(0.002)
            if ls.length>0.03: feats.append({'elev_m':int(lev),'major':bool(lev%100==0),'geometry':ls})
gpd.GeoDataFrame(feats,crs=4326).to_file(OUT+'contours_25m.geojson',driver='GeoJSON',COORDINATE_PRECISION=4)
plt.close(fig); print('contours',len(feats))
# legend image for elevation
# ---- LULC 2010 (RCMRD/ KFS LUC2010 30 m)
lc=warp(U+'OUTPUT/Clipped Land Use.tif',Resampling.mode,nod=0)
classes={1:('Urban / built-up','#e31a1c'),2:('Forest','#1b7837'),3:('Water','#2c7fb8'),4:('Bare land','#e6c07b'),5:('Mangrove','#01665e'),6:('Shrubland','#b8a07e'),7:('Grassland','#c2e699'),8:('Agriculture','#f781bf'),9:('Savannah','#a6d96a'),10:('Wetland','#35978f')}
img=np.zeros((Hh,W,4),dtype='uint8')
for k,(n,c) in classes.items():
    m=(lc==k)&inside; rgb=tuple(int(c[i:i+2],16) for i in (1,3,5)); img[m,:3]=rgb; img[m,3]=225
Image.fromarray(img).save(OV+'lulc_2010.png',optimize=True)
px_km2=((xmax-xmin)/W*111.32)*((ymax-ymin)/Hh*110.57)
tot=sum(((lc==k)&inside).sum() for k in classes)
stats['lulc2010']={n:{'km2':round(float(((lc==k)&inside).sum()*px_km2)),'pct':round(float(((lc==k)&inside).sum()/tot*100),2),'color':c} for k,(n,c) in classes.items()}
print(stats['lulc2010'])
# ---- population density (WorldPop 2019)
pp=warp(U+'Pop Census 2019/ken_ppp_2019_adjtocensus_u16bit_v2.tif',Resampling.sum,nod=65535)
pcm=LinearSegmentedColormap.from_list('p',['#ffffcc','#fd8d3c','#e31a1c','#800026','#3f007d'])
dens=pp/ (px_km2); v=np.log10(np.nan_to_num(dens)+1)/4
pim=(pcm(np.clip(v,0,1))*255).astype('uint8'); pim[:,:,3]=np.where(inside&(np.nan_to_num(pp)>0.5),210,0)
Image.fromarray(pim).save(OV+'population_2019.png',optimize=True)
stats['overlay_bounds']=bounds
json.dump(stats,open('stats_part3.json','w'),indent=1)
print(bounds, stats['elevation'])
# convert overlays to compact WebP for the web map
import os
for f in os.listdir(OV):
    if f.endswith('.png'):
        Image.open(OV+f).save(OV+f[:-4]+'.webp','WEBP',quality=82,method=6); os.remove(OV+f)
