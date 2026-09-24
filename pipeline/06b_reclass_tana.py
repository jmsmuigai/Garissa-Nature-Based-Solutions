# Reclassify DEM channels that follow the SRTM Tana main stem (run after 03 + 06)
import geopandas as gpd, json, pandas as pd
ch=gpd.read_file('ch_full.gpkg'); tm=gpd.read_file('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/tana_mainstem.geojson').to_crs(32737)
tb=tm.geometry.iloc[0].buffer(1500); frac=ch.geometry.intersection(tb).length/ch.length; ch['is_tana']=(frac>0.6)
ch['lagha_class']=[('Tana River (perennial)' if t else ('I – Major lagha (≥2,000 km²)' if a>=2000 else 'II – Large lagha (500–2,000 km²)' if a>=500 else 'III – Medium lagha (100–500 km²)' if a>=100 else 'IV – Minor lagha / gully (15–100 km²)')) for t,a in zip(ch.is_tana,ch.upstream_km2)]
q=ch.loc[~ch.is_tana,'ff_index'].quantile([.5,.75,.9]).values
ch['ff_hazard']=pd.cut(ch.ff_index,[-1,q[0],q[1],q[2],101],labels=['Low','Moderate','High','Very High']).astype(str); ch.loc[ch.is_tana,'ff_hazard']='Riverine (Tana)'
ch.to_file('ch_full.gpkg',driver='GPKG')
keep=['id','lagha_class','ff_hazard','ff_index','system','upstream_km2','strahler','length_km','slope_pct','near_town','dist_town_km','flooded_2023','geometry']
lag=ch[~ch.is_tana][keep].to_crs(4326); lag['geometry']=lag.simplify(0.0004); lag.to_file('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/laghas_classified.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
s=json.load(open('stats_part1.json')); L=ch[~ch.is_tana]
s['laghas']={'segments':int(len(L)),'length_km':round(L.length_km.sum()),'by_class_km':L.groupby('lagha_class').length_km.sum().round(0).to_dict(),'by_hazard_km':L.groupby('ff_hazard').length_km.sum().round(0).to_dict()}
json.dump(s,open('stats_part1.json','w'),indent=1)
