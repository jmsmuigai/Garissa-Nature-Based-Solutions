# Write county/sub-county layers and merge stats into NBSOS/data/stats.json (keeps curated history/meta blocks)
import geopandas as gpd, json, os
OUT='/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/data/'; s=json.load(open('stats_part5.json'))
cty=gpd.read_file('/Users/james/Library/CloudStorage/GoogleDrive-jmsmuigai@gmail.com/My Drive/GARISSADRM/NBSOS/../county.geojson').to_crs(4326)
gpd.GeoDataFrame({'name':['Garissa County'],'pcode':['KE007'],'area_km2':[s['county_area_km2']],'population_2019_census':[841353],'geometry':cty.geometry.simplify(0.0008)},crs=4326).to_file(OUT+'county_boundary.geojson',driver='GeoJSON',COORDINATE_PRECISION=5)
sub=gpd.read_file('sub.gpkg'); sub['color']=['#e76f51','#2a9d8f','#e9c46a','#7b2cbf','#1d6fb8','#f4a261','#52b788'][:len(sub)]
sub['geometry']=sub.simplify(0.0008); sub=sub.drop(columns=['sub_county']).rename(columns={'pop2019':'worldpop2019_settled'})
sub.to_file(OUT+'subcounties.geojson',driver='GeoJSON',COORDINATE_PRECISION=5); s['subcounties']=sub.drop(columns='geometry').to_dict('records')
old=json.load(open(OUT+'stats.json')) if os.path.exists(OUT+'stats.json') else {}
for k in ('meta','census_2019','history','drought_context','climate_facts','seven_forks_facts','model_discourse'):
    if k in old: s[k]=old[k]
json.dump(s,open(OUT+'stats.json','w'),indent=1,ensure_ascii=False); print('stats.json updated')
