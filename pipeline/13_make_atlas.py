# Garissa NBSOS reproducible pipeline — run from NBSOS/pipeline/work (see run_pipeline.sh)
"""Publication maps for the Garissa NBSOS atlas (matplotlib, offline)."""
import geopandas as gpd, numpy as np, json, warnings, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch, FancyArrow
from matplotlib.lines import Line2D
from PIL import Image
warnings.filterwarnings('ignore')
D='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; O='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/assets/maps/'; OV='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/assets/overlays/'
st=json.load(open(D+'stats.json')); ob=st['overlay_bounds']; ext=[ob[0][1],ob[1][1],ob[0][0],ob[1][0]]
R=lambda f: gpd.read_file(D+f)
cty=R('county_boundary.geojson'); sub=R('subcounties.geojson'); tana=R('tana_mainstem.geojson'); towns=R('towns.geojson')
_h=Image.open(OV+'hillshade.webp').convert('RGBA'); _bg=Image.new('RGBA',_h.size,(255,255,255,255)); _bg.alpha_composite(_h); hs=np.array(_bg.convert('L'))
logo=Image.open('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/assets/img/garissa_logo.png')
def base(title,sub_t,bbox=None,figsize=(11,12.5),hill=True):
    fig,ax=plt.subplots(figsize=figsize,dpi=110); fig.patch.set_facecolor('#f6f4ef')
    if hill: ax.imshow(hs,extent=ext,cmap='Greys_r',alpha=.35,zorder=0)
    cty.boundary.plot(ax=ax,color='#e9c46a',lw=7,alpha=.5,zorder=5); cty.boundary.plot(ax=ax,color='#8b3a1e',lw=1.8,zorder=6)
    tana.plot(ax=ax,color='#1d6fb8',lw=2.4,zorder=7)
    if bbox: ax.set_xlim(bbox[0],bbox[2]); ax.set_ylim(bbox[1],bbox[3])
    else: ax.set_xlim(38.6,41.65); ax.set_ylim(-2.1,1.08)
    ax.set_aspect('equal'); ax.tick_params(labelsize=7,colors='#6b7884')
    for s in ax.spines.values(): s.set_color('#cfc8b8')
    fig.text(.07,.955,title,fontsize=19,fontweight='bold',color='#15212b',family='DejaVu Serif')
    fig.text(.07,.93,sub_t,fontsize=10,color='#44525e')
    la=fig.add_axes([.86,.915,.075,.075]); la.imshow(logo); la.axis('off')
    x0,x1=ax.get_xlim(); y0,y1=ax.get_ylim()
    ax.annotate('N',xy=(x1-(x1-x0)*.05,y1-(y1-y0)*.05),xytext=(x1-(x1-x0)*.05,y1-(y1-y0)*.12),arrowprops=dict(facecolor='#15212b',width=4,headwidth=12),ha='center',fontsize=12,fontweight='bold',zorder=20)
    km=50 if (x1-x0)>1 else 5; deg=km/111.32
    ax.plot([x0+(x1-x0)*.05,x0+(x1-x0)*.05+deg],[y1-(y1-y0)*.05]*2,color='#15212b',lw=4,zorder=20,solid_capstyle='butt')
    ax.text(x0+(x1-x0)*.05+deg/2,y1-(y1-y0)*.035,f'{km} km',ha='center',fontsize=8,zorder=20)
    fig.text(.07,.03,'County Government of Garissa · NBSOS platform 2026 · Data: UNOSAT/UNITAR, SRTM, HydroSHEDS, LUC2010, WorldPop, County GIS · WGS84',fontsize=7.5,color='#6b7884')
    return fig,ax
def lab_towns(ax,col='#15212b'):
    for _,r in towns.iterrows(): ax.plot(r.geometry.x,r.geometry.y,'o',ms=4,color=col,zorder=15); ax.text(r.geometry.x+.03,r.geometry.y,r['name'],fontsize=7.5,zorder=15,color=col,fontweight='bold')
def save(fig,name,ax,handles=None,loc='lower right'):
    if handles: ax.legend(handles=handles,loc=loc,fontsize=8,framealpha=.92,title_fontsize=9)
    fig.savefig(O+name+'.png',bbox_inches='tight',facecolor=fig.get_facecolor()); plt.close(fig)
    im=Image.open(O+name+'.png').convert('RGB'); im.save(O+name+'.jpg',quality=86,optimize=True); import os; os.remove(O+name+'.png'); print(name)
# 1 admin
fig,ax=base('Garissa County — administrative overview','Sub-counties (county GIS), towns, River Tana and Dadaab refugee camps')
sub.plot(ax=ax,color=sub.color,alpha=.35,edgecolor=sub.color,lw=1.5,zorder=3)
for _,r in sub.iterrows(): p=r.geometry.representative_point(); ax.text(p.x,p.y,r['name'],ha='center',fontsize=11,fontweight='bold',color='#15212b',zorder=16)
R('refugee_camps.geojson').plot(ax=ax,color='#ff006e',zorder=8); lab_towns(ax)
save(fig,'01_admin_overview',ax,[Patch(color=c,alpha=.5,label=n) for n,c in zip(sub['name'],sub.color)]+[Line2D([],[],color='#1d6fb8',lw=2.4,label='River Tana'),Patch(color='#ff006e',label='Refugee camps')])
# 2 elevation
fig,ax=base('Elevation & terrain','SRTM (analysed at 60 m): the county falls from ~500 m in the north-west to near sea level in Ijara/Hulugho',hill=False)
el=np.array(Image.open(OV+'elevation_hillshade.webp')); ax.imshow(el,extent=ext,zorder=1)
C=R('contours_25m.geojson'); C[C.major].plot(ax=ax,color='#5d4037',lw=.8,zorder=4)
lab_towns(ax)
import matplotlib.cm as cm; from matplotlib.colors import LinearSegmentedColormap, Normalize
cmp=LinearSegmentedColormap.from_list('h',['#0b6e4f','#3aa66a','#a8d47a','#f1e38b','#e7b35a','#c9793a','#9c4a2a','#f4f1ea'])
cb=fig.colorbar(cm.ScalarMappable(Normalize(4,500),cmp),ax=ax,shrink=.45,pad=.01); cb.set_label('m a.s.l.')
save(fig,'02_elevation',ax,[Line2D([],[],color='#5d4037',lw=.8,label='100 m contours')])
# 3 LULC
fig,ax=base('Land use / land cover (LUC2010)','Savannah and shrubland cover ~94% of the county; riverine forest and irrigated farms hug the Tana')
ax.imshow(np.array(Image.open(OV+'lulc_2010.webp')),extent=ext,zorder=1)
save(fig,'03_land_cover',ax,[Patch(color=v['color'],label=f"{k} ({v['pct']}%)") for k,v in st['lulc2010'].items() if v['km2']>0])
# 4 laghas class
LC={'I – Major lagha (≥2,000 km²)':('#7b2cbf',2.4),'II – Large lagha (500–2,000 km²)':('#e63946',1.7),'III – Medium lagha (100–500 km²)':('#f77f00',1.1),'IV – Minor lagha / gully (15–100 km²)':('#fcbf49',.6)}
lg=R('laghas_classified.geojson')
fig,ax=base('Laghas classified by catchment size',f"{st['laghas']['length_km']:,} km of seasonal channels derived from SRTM flow accumulation (≥15 km² catchment)")
for k,(c,w) in list(LC.items())[::-1]: lg[lg.lagha_class==k].plot(ax=ax,color=c,lw=w,zorder=4)
lab_towns(ax); save(fig,'04_laghas_by_class',ax,[Line2D([],[],color=c,lw=w*1.5,label=k) for k,(c,w) in LC.items()])
# 5 hazard
HZ={'Very High':'#b5172a','High':'#e76f51','Moderate':'#e9c46a','Low':'#8ecae6'}
fig,ax=base('Lagha flash-flood hazard index','Catchment size + channel slope + exposure of buildings, schools, clinics and towns + 2023 flooding')
for k in ['Low','Moderate','High','Very High']: lg[lg.ff_hazard==k].plot(ax=ax,color=HZ[k],lw={'Very High':2.2,'High':1.6,'Moderate':1,'Low':.6}[k],zorder=4)
lab_towns(ax); save(fig,'05_lagha_flash_flood_hazard',ax,[Line2D([],[],color=c,lw=3,label=f"{k} ({st['laghas']['by_hazard_km'].get(k,0):,.0f} km)") for k,c in HZ.items()])
# 6 floods 2023 vs 2024
fig,ax=base('UNOSAT satellite flood evidence: 2023 El Niño vs 2024 long rains','VIIRS maximum flood water: 24–28 Nov 2023 (≈198,400 ha in county) and 24–28 Apr 2024 (≈11,800 ha)')
R('flood_2023_viirs.geojson').plot(ax=ax,color='#7209b7',alpha=.55,zorder=3); R('flood_2024_viirs.geojson').plot(ax=ax,color='#00b4d8',alpha=.8,zorder=4)
R('flood_2023_dadaab.geojson').plot(ax=ax,color='#3a0ca3',zorder=5); R('flood_2023_town.geojson').plot(ax=ax,color='#4361ee',zorder=5)
lab_towns(ax); save(fig,'06_unosat_floods_2023_2024',ax,[Patch(color='#7209b7',alpha=.6,label='VIIRS max flood Nov 2023 (El Niño)'),Patch(color='#00b4d8',label='VIIRS max flood Apr 2024'),Patch(color='#3a0ca3',label='Sentinel-2/Landsat flood Dadaab Nov 2023'),Patch(color='#4361ee',label='Sentinel-2 flood Garissa City Nov 2023')])
# 7 Garissa town
bb=(39.575,-0.535,39.73,-0.385)
fig,ax=base('Garissa Town — floods, affected buildings & flash-flood laghas','UNOSAT PlanetScope 05 May 2024 (3,377 affected buildings), Sentinel-2 26 Nov 2023, SRTM town drainage & NBS interception sites',bbox=bb,figsize=(11,11))
R('flood_2023_town.geojson').plot(ax=ax,color='#4361ee',alpha=.35,zorder=2); R('flood_2024_town.geojson').plot(ax=ax,color='#00b4d8',alpha=.6,zorder=3)
tl=R('garissa_town_laghas.geojson'); tl.plot(ax=ax,color=np.where(tl.crosses_hotspot,'#ff4d6d','#ff9f1c'),lw=np.where(tl.upstream_km2>=15,2,.8),zorder=4)
R('structures_affected_2023.geojson').cx[bb[0]:bb[2],bb[1]:bb[3]].plot(ax=ax,color='#ff006e',markersize=1.2,zorder=5)
R('structures_affected_2024.geojson').plot(ax=ax,color='#fb5607',markersize=1.5,zorder=6)
n=R('nbs_candidate_sites.geojson'); nt=n.cx[bb[0]:bb[2],bb[1]:bb[3]]
R('nbs_diversion_channels.geojson').cx[bb[0]:bb[2],bb[1]:bb[3]].plot(ax=ax,color='#00a896',lw=3,zorder=7)
R('nbs_storage_areas.geojson').cx[bb[0]:bb[2],bb[1]:bb[3]].plot(ax=ax,color='#48cae4',edgecolor='#00a896',zorder=7)
nt.plot(ax=ax,color='#9d0208',markersize=120,marker='s',edgecolor='white',zorder=8)
for _,r in nt.iterrows(): ax.text(r.geometry.x+.002,r.geometry.y+.002,r.site_id,fontsize=8,fontweight='bold',zorder=9,color='#9d0208')
save(fig,'07_garissa_town_flash_floods',ax,[Patch(color='#00b4d8',alpha=.6,label='Flood May 2024 (PlanetScope)'),Patch(color='#4361ee',alpha=.35,label='Flood Nov 2023 (Sentinel-2)'),Line2D([],[],marker='o',ls='',color='#fb5607',label='Affected buildings 2024'),Line2D([],[],marker='o',ls='',color='#ff006e',label='Potentially affected 2023'),Line2D([],[],color='#ff4d6d',lw=2,label='Town lagha crossing affected area'),Line2D([],[],color='#ff9f1c',lw=1,label='Other town drainage'),Line2D([],[],marker='s',ls='',color='#9d0208',ms=10,label='NBS interception site'),Line2D([],[],color='#00a896',lw=3,label='Indicative diversion')],loc='upper right')
# 8 schools & health exposure
EX={'Very High':'#b5172a','High':'#e76f51','Moderate':'#e9a23b','Low':'#2a9d8f'}
S=R('schools.geojson'); H=R('health_facilities.geojson')
fig,ax=base('Schools & health facilities — flood exposure',f"County WASH surveys: {len(S)} schools and {len(H)} health facilities classified by flood exposure (UNOSAT extents, Tana & lagha proximity)")
sub.boundary.plot(ax=ax,color='#999',lw=.6,zorder=2)
for k,c in EX.items():
    S[S.flood_exposure==k].plot(ax=ax,color=c,marker='o',markersize=26,edgecolor='white',lw=.5,zorder=6)
    H[H.flood_exposure==k].plot(ax=ax,color=c,marker='P',markersize=70,edgecolor='#15212b',lw=.6,zorder=7)
lab_towns(ax); save(fig,'08_schools_health_exposure',ax,[Line2D([],[],marker='o',ls='',color=c,label=f'{k}') for k,c in EX.items()]+[Line2D([],[],marker='o',ls='',color='#777',label='● School'),Line2D([],[],marker='P',ls='',color='#777',ms=9,label='✚ Health facility')])
# 9 water
fig,ax=base('Water points — pans & boreholes',f"{len(R('water_pans.geojson'))} county water pans and {len(R('boreholes.geojson'))} surveyed boreholes; gaps >8 km from any pan are targeted by new NBS pans")
W=R('water_pans.geojson'); B=R('boreholes.geojson')
W.plot(ax=ax,color='#00b4d8',markersize=14,edgecolor='white',lw=.3,zorder=5); B.plot(ax=ax,color=np.where(B.functional.astype(str).str.contains('Yes|yes'),'#023e8a','#9d0208'),marker='^',markersize=22,zorder=6)
lab_towns(ax); save(fig,'09_water_points',ax,[Line2D([],[],marker='o',ls='',color='#00b4d8',label='Water pan'),Line2D([],[],marker='^',ls='',color='#023e8a',label='Borehole – functional'),Line2D([],[],marker='^',ls='',color='#9d0208',label='Borehole – not functional / unknown')])
# 10 NBS
NB={'Flood detention & retention basin (hafir)':'#d62828','Garissa Town flash-flood interception (detention basin + green corridor)':'#9d0208','Sand dam / sub-surface dam':'#bc6c25','Off-channel water pan (diversion-fed)':'#0096c7','Check dams, gully plugs & re-greening (land restoration)':'#2d6a4f','Flood-spreading bunds & spate irrigation (Zai/half-moons)':'#e9a23b'}
fig,ax=base('Proposed nature-based solutions — candidate sites',f"{len(n)} indicative sites & {len(R('nbs_diversion_channels.geojson'))} diversion channels from terrain, exposure & land-cover rules (field validation required)")
lg[lg.lagha_class.str.startswith(('I ','II'))].plot(ax=ax,color='#8ecae6',lw=1,zorder=3)
R('tana_riparian_priority.geojson').plot(ax=ax,color='#1b4332',lw=4,alpha=.6,zorder=4)
for k,c in NB.items(): n[n.nbs_type==k].plot(ax=ax,color=c,markersize=70,marker='s',edgecolor='white',zorder=8)
lab_towns(ax); save(fig,'10_nbs_candidate_sites',ax,[Line2D([],[],marker='s',ls='',color=c,ms=9,label=k) for k,c in NB.items()]+[Line2D([],[],color='#1b4332',lw=4,alpha=.6,label='Tana riparian restoration reaches')],loc='lower left')
# 11 seven forks
fig,ax=base('Seven Forks dams → Garissa: the flood-wave route','SRTM-derived Tana flow path, upper catchments (≈11,860 km² above Kiambere) and travel time at 0.8–1.5 m/s',bbox=(36.4,-1.6,40.4,0.6),figsize=(13,9),hill=False)
R('upper_tana_catchments.geojson').plot(ax=ax,color='#9d4edd',alpha=.18,edgecolor='#9d4edd',zorder=2)
R('tana_flowpath.geojson').plot(ax=ax,color='#f72585',lw=3,zorder=6)
for _,r in R('tana_travel_markers.geojson').iterrows(): ax.plot(r.geometry.x,r.geometry.y,'o',color='#f72585',mec='white',zorder=7); ax.text(r.geometry.x,r.geometry.y+.05,f"{r.km_upstream} km\n{r.eta_h_fast}–{r.eta_h_slow} h",fontsize=7,ha='center',zorder=8)
for _,r in R('seven_forks_dams.geojson').iterrows(): ax.plot(r.geometry.x,r.geometry.y,'s',ms=9,color='#7b2cbf',mec='white',zorder=9); ax.text(r.geometry.x-.05,r.geometry.y-.09 if 'Kam' in r['name'] or 'Kind' in r['name'] else r.geometry.y+.05,r['name'].replace(' Dam',''),fontsize=8,fontweight='bold',color='#5a189a',zorder=9,ha='right')
for nme,x,y in [('Mt Kenya',37.31,-0.15),('Aberdares',36.7,-0.4),('Garissa',39.646,-0.4536)]: ax.plot(x,y,'^' if nme!='Garissa' else '*',ms=12,color='#15212b',zorder=9); ax.text(x+.05,y+.05,nme,fontsize=10,fontweight='bold',zorder=9)
save(fig,'11_seven_forks_to_garissa',ax,[Patch(color='#9d4edd',alpha=.3,label='Upper Tana catchments (Masinga ≈7,100 km²; Kiambere ≈11,860 km²)'),Line2D([],[],color='#f72585',lw=3,label='Flood-wave route (≈400 km Masinga→Garissa)'),Line2D([],[],marker='s',ls='',color='#7b2cbf',label='Seven Forks dams (KenGen)')],loc='lower left')
# 12 Dadaab
bb=(40.17,-0.08,40.43,0.29)
fig,ax=base('Dadaab refugee complex — El Niño 2023 flooding','UNOSAT Landsat-8/Sentinel-2 (21–26 Nov 2023): 11,063 ha flooded; 4,539 structures potentially affected',bbox=bb,figsize=(10,12))
R('flood_2023_dadaab.geojson').plot(ax=ax,color='#3a0ca3',alpha=.5,zorder=3); R('refugee_camps.geojson').boundary.plot(ax=ax,color='#ff006e',lw=2,zorder=4)
R('structures_affected_2023.geojson').cx[bb[0]:bb[2],bb[1]:bb[3]].plot(ax=ax,color='#ff006e',markersize=1,zorder=5)
lg.cx[bb[0]:bb[2],bb[1]:bb[3]].plot(ax=ax,color='#f77f00',lw=1.4,zorder=4)
n.cx[bb[0]:bb[2],bb[1]:bb[3]].plot(ax=ax,color='#d62828',marker='s',markersize=90,edgecolor='white',zorder=8)
for _,r in R('refugee_camps.geojson').iterrows(): p=r.geometry.representative_point(); ax.text(p.x,p.y,r['name'],fontsize=11,fontweight='bold',color='#15212b',zorder=9)
save(fig,'12_dadaab_2023_flooding',ax,[Patch(color='#3a0ca3',alpha=.5,label='Flood water Nov 2023'),Line2D([],[],color='#ff006e',lw=2,label='Camp boundary'),Line2D([],[],marker='o',ls='',color='#ff006e',label='Potentially affected structure'),Line2D([],[],color='#f77f00',lw=1.4,label='Lagha'),Line2D([],[],marker='s',ls='',color='#d62828',label='NBS site')])
