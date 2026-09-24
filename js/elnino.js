/* El Niño Watch — live ECMWF / GFS / ICON, ECMWF ensemble, GloFAS, feeds & AI briefing */
(async function(){
const $=s=>document.querySelector(s);const fmt=(n,d=0)=>Number(n).toLocaleString('en-US',{maximumFractionDigits:d});
const OM='https://api.open-meteo.com/v1/forecast';const TZ='&timezone=Africa%2FNairobi';
const sum=a=>a.reduce((x,y)=>x+(y||0),0);
const M={ecmwf_ifs025:['ECMWF (European)','#e9a23b'],gfs_seamless:['GFS (American)','#0e9aa7'],icon_seamless:['ICON (German)','#7b2cbf']};
const st=await fetch('data/stats.json').then(r=>r.json()).catch(()=>({}));
let fxChart;
async function fx(lat,lon){
  const d=await fetch(`${OM}?latitude=${lat}&longitude=${lon}&daily=precipitation_sum&models=${Object.keys(M)}&past_days=7&forecast_days=16${TZ}`).then(r=>r.json());
  const D=d.daily, today=new Date().toISOString().slice(0,10), i0=D.time.indexOf(today)>=0?D.time.indexOf(today):7;
  const ds=[];Object.entries(M).forEach(([k,[n,c]])=>{const a=D['precipitation_sum_'+k]||[];let cum=0;
    ds.push({type:'bar',label:n,data:a,backgroundColor:c+'cc',yAxisID:'y'});
    ds.push({type:'line',label:n+' – cumulative (forecast)',data:a.map((v,i)=>i<i0?null:(cum+=v||0)),borderColor:c,borderDash:[5,4],pointRadius:0,yAxisID:'y2',tension:.25});});
  if(fxChart)fxChart.destroy();
  fxChart=new Chart($('#cFx'),{data:{labels:D.time.map(t=>t.slice(5)),datasets:ds},options:{interaction:{mode:'index',intersect:false},plugins:{annotation:{},legend:{position:'bottom'}},scales:{y:{title:{display:true,text:'mm/day'}},y2:{position:'right',grid:{display:false},title:{display:true,text:'cumulative mm'}}}}});
  $('#modelcards').innerHTML=Object.entries(M).map(([k,[n,c]])=>{const a=(D['precipitation_sum_'+k]||[]).slice(i0);const t7=sum(a.slice(0,7)),t16=sum(a);const wet=a.findIndex(v=>v>=5);const heavy=a.findIndex(v=>v>=20);
    return `<div class="kpi" style="--c:${c}"><div class="l">${n}</div><div class="v">${fmt(t7,0)} <small style="font-size:.9rem">mm / 7 d</small></div><div class="s">${fmt(t16,0)} mm over the forecast · first rain day ≥5 mm: <b>${wet>=0?D.time[i0+wet]:'none'}</b> · heavy ≥20 mm: <b>${heavy>=0?D.time[i0+heavy]:'none'}</b></div></div>`;}).join('');
  return {D,i0};
}
function firstDay(D,i0,k,thr){const a=(D['precipitation_sum_'+k]||[]);for(let i=i0;i<a.length;i++)if((a[i]||0)>=thr)return D.time[i];return null;}
try{
  const {D,i0}=await fx(-0.4536,39.646);
  $('#upd').textContent='Live data updated '+new Date().toLocaleString()+' · Open-Meteo (ECMWF IFS, NOAA GFS, DWD ICON) · Copernicus GloFAS';
  // Q1
  const e5=firstDay(D,i0,'ecmwf_ifs025',5),g5=firstDay(D,i0,'gfs_seamless',5);
  $('#a1').textContent=e5||g5?`Models: ${e5||'no rain'} (ECMWF) · ${g5||'no rain'} (GFS)`:'Onset 2nd–3rd week of October';
  $('#a1t').innerHTML=`<b>Official KMD outlook:</b> OND 2026 rains start in Garissa in the <b>2nd–3rd week of October</b>, above average, peaking in <b>October–November</b>. The model dates show the first day of ≥5 mm within the 16-day window. ${!(e5||g5)?'Neither model shows meaningful rain at Garissa in the next 16 days, which is consistent with the late-October onset.':''}`;
  // Q2 flash + riverine
  const e30=firstDay(D,i0,'ecmwf_ifs025',30),g30=firstDay(D,i0,'gfs_seamless',30);
  const cat=await fetch(`${OM}?latitude=-0.25,-0.6,0.25,-0.85&longitude=37.55,36.7,37.95,37.55&daily=precipitation_sum&models=ecmwf_ifs025,gfs_seamless&forecast_days=15${TZ}`).then(r=>r.json());
  const arr=Array.isArray(cat)?cat:[cat];const catMean=k=>{const n=arr[0].daily.time.length;return [...Array(n)].map((_,i)=>arr.reduce((s,a)=>s+(a.daily['precipitation_sum_'+k][i]||0),0)/arr.length);};
  const ce=catMean('ecmwf_ifs025'),cg=catMean('gfs_seamless');const ce14=sum(ce),cg14=sum(cg);
  let cum=0,trig=null;ce.forEach((v,i)=>{cum+=v;if(trig===null&&cum>=100)trig=i;});
  const riv=trig!==null?new Date(Date.parse(arr[0].daily.time[trig])+3*864e5).toISOString().slice(0,10):null;
  $('#a2').textContent=(e30||g30)?`Flash-flood risk from ${e30||g30}`:(riv?`Riverine risk ≈ ${riv}`:'Highest risk: late Oct – Dec 2026');
  $('#a2t').innerHTML=`<b>Flash floods (laghas):</b> within hours of local rain above about 30 mm/day. ${e30||g30?`Forecast: ECMWF ${e30||'—'}, GFS ${g30||'—'}.`:'No day ≥30 mm forecast in the next 16 days.'}<br><b>Tana riverine floods:</b> 3–5 days after the upper catchment passes about 100 mm and the dams spill. ${riv?`ECMWF passes 100 mm on ${arr[0].daily.time[trig]}, so the wave would reach Garissa around <b>${riv}</b>.`:'Not reached in the 15-day window.'} By analogy with 2023 (floods from early November), the <b>peak window is late October to December 2026</b>.`;
  // Q3 spill
  const worst=Math.max(ce14,cg14);const lvl=worst>200?['Very likely',95]:worst>100?['Likely',70]:worst>50?['Possible',45]:['Unlikely in the next 2 weeks',15];
  $('#a3').textContent=lvl[0];$('#g3').style.left=`calc(${lvl[1]}% - 3px)`;
  $('#a3t').innerHTML=`Upper-catchment rain over 14 days: <b>ECMWF ${fmt(ce14,0)} mm</b> vs <b>GFS ${fmt(cg14,0)} mm</b>. KMD reports the reservoirs are <b>already near full</b>, so even moderate totals can trigger releases. Thresholds used: 50, 100 and 200 mm in 14 days. <i>This is an indicative heuristic, not a KenGen operating forecast.</i>`;
  new Chart($('#cCat'),{type:'line',data:{labels:arr[0].daily.time.map(t=>t.slice(5)),datasets:[{label:'ECMWF cumulative',data:ce.map((v,i)=>sum(ce.slice(0,i+1))),borderColor:'#e9a23b',fill:false},{label:'GFS cumulative',data:cg.map((v,i)=>sum(cg.slice(0,i+1))),borderColor:'#0e9aa7'},{label:'Spill-watch threshold 100 mm',data:ce.map(()=>100),borderColor:'#b5172a',borderDash:[6,4],pointRadius:0}]},options:{plugins:{legend:{position:'bottom'}},scales:{y:{title:{display:true,text:'mm'}}}}});
  $('#ecNow').innerHTML=`<b>Live now:</b> ECMWF gives ${fmt(ce14,0)} mm over the upper Tana in 14 days (max single point ${fmt(Math.max(...arr.map(a=>sum(a.daily.precipitation_sum_ecmwf_ifs025))),0)} mm).`;
  $('#gfNow').innerHTML=`<b>Live now:</b> GFS gives ${fmt(cg14,0)} mm over the upper Tana in 14 days (max single point ${fmt(Math.max(...arr.map(a=>sum(a.daily.precipitation_sum_gfs_seamless))),0)} mm).`;
}catch(e){$('#upd').textContent='Live model data unavailable (offline?). Official outlook: KMD onset 2nd–3rd week of Oct 2026; NOAA very strong El Niño.';['#a1','#a2','#a3'].forEach((s,i)=>$(s).textContent=['Onset 2nd–3rd week of Oct 2026','Peak risk late Oct – Dec 2026','Reservoirs near full: watch alerts'][i]);}
$('#loc').onchange=e=>{const[a,b]=e.target.value.split(',');fx(a,b).catch(()=>{});};
// ensemble
try{const pts=[['Garissa',-0.4536,39.646],['Dadaab',0.06,40.31],['Mt Kenya',-0.25,37.55],['Aberdares',-0.6,36.7]];
  const res=await Promise.all(pts.map(([n,a,b])=>fetch(`https://ensemble-api.open-meteo.com/v1/ensemble?latitude=${a}&longitude=${b}&daily=precipitation_sum&models=ecmwf_ifs025&forecast_days=7${TZ}`).then(r=>r.json())));
  const thr=[10,25,50,100];const prob=res.map(d=>{const ks=Object.keys(d.daily).filter(k=>k.startsWith('precipitation_sum'));const tot=ks.map(k=>sum(d.daily[k]));return thr.map(t=>Math.round(tot.filter(v=>v>t).length/tot.length*100));});
  new Chart($('#cEns'),{type:'bar',data:{labels:thr.map(t=>`>${t} mm / 7 d`),datasets:pts.map(([n],i)=>({label:n,data:prob[i],backgroundColor:['#e76f51','#f4a261','#7b2cbf','#9d4edd'][i]}))},options:{plugins:{legend:{position:'bottom'}},scales:{y:{max:100,title:{display:true,text:'% of members'}}}}});
}catch(e){$('#cEns').outerHTML='<p class="muted">Ensemble data unavailable offline.</p>';}
// GloFAS
try{const cand=[[-0.463,39.632],[-0.45,39.62],[-0.475,39.64],[-0.44,39.61]];
  const rs=await Promise.all(cand.map(([a,b])=>fetch(`https://flood-api.open-meteo.com/v1/flood?latitude=${a}&longitude=${b}&daily=river_discharge,river_discharge_mean,river_discharge_max&past_days=60&forecast_days=30`).then(r=>r.json()).catch(()=>null)));
  const best=rs.filter(Boolean).sort((x,y)=>sum(y.daily.river_discharge_mean)-sum(x.daily.river_discharge_mean))[0];const d=best.daily;const today=new Date().toISOString().slice(0,10);
  new Chart($('#cGlo'),{type:'line',data:{labels:d.time.map(t=>t.slice(5)),datasets:[{label:'GloFAS discharge (m³/s)',data:d.river_discharge,borderColor:'#1d6fb8',backgroundColor:'#1d6fb833',fill:true,pointRadius:0},{label:'Long-term mean',data:d.river_discharge_mean,borderColor:'#2a9d8f',borderDash:[4,4],pointRadius:0},{label:'Long-term max',data:d.river_discharge_max,borderColor:'#b5172a',borderDash:[6,4],pointRadius:0}]},options:{plugins:{legend:{position:'bottom'}},scales:{y:{title:{display:true,text:'m³/s'}}}}});
  const i=d.time.indexOf(today);$('#gloNote').textContent=`GloFAS cell ${best.latitude.toFixed(3)}, ${best.longitude.toFixed(3)} · today ≈ ${fmt(d.river_discharge[i]||0)} m³/s (mean ${fmt(d.river_discharge_mean[i]||0)}) · 30-day forecast peak ${fmt(Math.max(...d.river_discharge.slice(i)))} m³/s.`;
}catch(e){$('#gloNote').textContent='GloFAS data unavailable offline.';}
// feed
const curated=[
 ['2026-09-24','County Government of Garissa','NBSOS inception meeting and field mission in Garissa (UTU, World Bank GFDRR, ESA, UN).','about.html'],
 ['2026-09-21','Kenya Red Cross (Garissa)','ICHA drone mapping of River Tana breach points shared, to guide riverbank restoration for farms (Qahira, Nasri and Medina groups supported after the 2023 floods).','community.html'],
 ['2026-09-17','Garissa Lands, Survey & Physical Planning','Garissa Town Development Plan and 5 KISIP settlement plans and shapefiles shared with the NBSOS team.','open-science.html'],
 ['2026-09','MeteoKenya','El Niño rains have started: heavy this week, a break next week, resuming in October. ECMWF is bullish (~300 mm Mt Kenya/Aberdares/coast); GFS is cautious.','https://x.com/MeteoKenya/status/2102256059393978723'],
 ['2026-09-10','NOAA Climate Prediction Center','El Niño Advisory. Niño-3.4 ≈ +1.8 °C. >90% chance of a very strong event through winter 2026-27.','https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml'],
 ['2026-08-27','Kenya Meteorological Department','OND 2026 outlook: above-average rain over ~80% of Kenya, including Garissa. Onset in the north-east in the 2nd–3rd week of October.','https://www.the-star.co.ke/news/2026-08-27-brace-for-wetter-than-normal-october-dec-rains'],
 ['2026-08','Government of Kenya','Garissa named the highest-risk county: ≈89,000 households projected affected; KSh 1.413 bn for anticipatory action and response; 5 displacement sites.','https://thekenyatimes.com/latest-kenya-times-news/el-nino-rains-garissa/'],
 ['2026-07','KMD','Seven Forks dam levels "almost at full capacity" before the rains (Principal Meteorologist Z. Misiani).','https://thekenyatimes.com/weather/kenya-met-releases-timeline-for-expected-el-nino-rains/'],
 ['2026-05-10','The Star','About 10,000 families flee their homes in Garissa as the Tana floods.','https://www.the-star.co.ke/news/2026-05-10-flood-disaster-hits-garissa-as-10000-families-flee-homes'],
 ['2026-04-29','Ministry of Interior','Seven Forks overflow alert: Garissa, Hola and Garsen told to expect widespread flooding, peaking 2–3 May.','https://www.the-star.co.ke/news/2026-04-29-seven-forks-dams-near-overflow-as-flood-risk-rises']];
const fe=$('#feed');fe.innerHTML=curated.map(([d,s,t,u])=>`<div class="it"><div class="s">${d} · ${s}</div><div>${t} <a href="${u}" ${u.startsWith('http')?'target="_blank" rel="noopener"':''}>↗</a></div></div>`).join('');
fetch('/api/feeds').then(r=>r.json()).then(j=>{const live=(j.items||[]).map(x=>`<div class="it" style="border-color:#0e9aa7"><div class="s">🔴 LIVE · ${x.date||''} · ${x.source}</div><div>${x.title} <a href="${x.url}" target="_blank" rel="noopener">↗</a></div></div>`).join('');fe.insertAdjacentHTML('afterbegin',live);}).catch(()=>{});
// briefing
document.querySelectorAll('[data-b]').forEach(b=>b.onclick=async()=>{const el=$('#brief');el.textContent='⏳ Gemini is reading the live forecast…';
  try{const j=await fetch('/api/briefing?lang='+b.dataset.b).then(r=>r.json());if(j.error)throw new Error(j.error);el.innerHTML=j.text.replace(/\*\*(.+?)\*\*/g,'<b>$1</b>')+`<div class="small" style="color:#9fb5bf;margin-top:10px">${j.model} · generated ${new Date(j.generated).toLocaleString()}</div>`;}
  catch(e){el.textContent='AI briefing unavailable: '+e.message+'. Start server.py with GEMINI_API_KEY in NBSOS/.env.';}});
// history
const H=st.history||[];$('#hist tbody').innerHTML=H.map(h=>`<tr><td><b>${h.year}</b></td><td>${h.event}</td><td>${h.impact}</td><td class="small">${h.source}</td></tr>`).join('');
const f=st.floods||{},s=st.structures||{};
new Chart($('#cHist'),{type:'bar',data:{labels:['Nov 2023 (El Niño)','Apr–May 2024'],datasets:[{label:'Flood water inside county (ha, VIIRS)',data:[f.flood_2023_viirs?.area_in_county_ha,f.flood_2024_viirs?.area_in_county_ha],backgroundColor:'#4361ee',yAxisID:'y'},{label:'Flood-affected structures (UNOSAT)',data:[(s.garissa_city_2023_affected||0)+(s.dadaab_2023_affected||0),s.garissa_town_2024_affected],backgroundColor:'#fb5607',yAxisID:'y2'}]},options:{scales:{y:{type:'logarithmic',title:{display:true,text:'ha'}},y2:{position:'right',grid:{display:false},title:{display:true,text:'structures'}}},plugins:{legend:{position:'bottom'}}}});
// dams
fetch('data/seven_forks_dams.geojson').then(r=>r.json()).then(d=>$('#dams').innerHTML=d.features.map(x=>{const p=x.properties;return `<tr><td><b>${p.name}</b></td><td>${p.commissioned}</td><td>${p.capacity_MW}</td><td>${fmt(p.storage_MCM)}</td><td>${p.river_km_to_garissa}</td><td>${p.travel_time_h_fast}–${p.travel_time_h_slow} h</td></tr>`;}).join(''));
})();
