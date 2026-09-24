/* Garissa NBSOS — shared shell: header, nav, footer, theme, language, counters, tables, AI images */
(function(){
const PAGES=[
 ['index.html','home'],['map.html','map'],['nbs-plan.html','plan'],['elnino.html','elnino'],['floods.html','floods'],
 ['impact.html','impact'],['community.html','community'],['open-science.html','science'],['gallery.html','gallery'],['about.html','about']];
const I18N={
 en:{home:'Home',map:'Map',plan:'NBS Plan',elnino:'El Niño Watch',floods:'Floods',impact:'KPIs & Impact',community:'Community',science:'Open Science',gallery:'Gallery',about:'About',
     alert:'El Niño Advisory in force — KMD expects above-average Oct–Dec rains; onset in Garissa 2nd–3rd week of October 2026.',live:'Live',ask:'Ask the NBSOS assistant'},
 so:{home:'Hoyga',map:'Khariidad',plan:'Qorshaha NBS',elnino:'El Niño',floods:'Daadad',impact:'Natiijooyin',community:'Bulshada',science:'Saynis Furan',gallery:'Sawirro',about:'Nagu Saabsan',
     alert:'Digniin El Niño ayaa jirta — KMD waxay filaysaa roob ka badan celceliska Okt–Dis; roobku wuxuu Garissa ka bilaabanayaa toddobaadka 2aad–3aad ee Oktoobar 2026.',live:'Toos',ask:'Weydii kaaliyaha NBSOS'},
 sw:{home:'Nyumbani',map:'Ramani',plan:'Mpango NBS',elnino:'El Niño',floods:'Mafuriko',impact:'Viashiria',community:'Jamii',science:'Sayansi Huria',gallery:'Picha',about:'Kuhusu',
     alert:'Tahadhari ya El Niño — KMD inatarajia mvua juu ya wastani Okt–Des; mvua kuanza Garissa wiki ya 2–3 ya Oktoba 2026.',live:'Moja kwa moja',ask:'Uliza msaidizi wa NBSOS'}};
const FULL={home:'Home',map:'Map Dashboard',plan:'NBS Plan & Sites',elnino:'El Niño Watch (live)',floods:'Flood Analytics',impact:'KPIs, Objectives & Gaps',community:'Community Manual (EN·SO·SW)',science:'Open Science & Data',gallery:'Gallery & Map Atlas',about:'About & Partners'};
const store={get:k=>{try{return localStorage.getItem(k)}catch(e){return null}},set:(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}}};
const lang=store.get('nbsos-lang')||'en'; window.NBSOS_LANG=lang;
const theme=store.get('nbsos-theme')||(document.body.dataset.defaultTheme||'light');
document.documentElement.setAttribute('data-theme',theme);
const here=(location.pathname.split('/').pop()||'index.html');
const T=I18N[lang]||I18N.en;
function header(){
  const nav=PAGES.map(([h,k])=>`<a href="${h}" class="${h===here?'active':''}" data-i18n="${k}">${T[k]}</a>`).join('');
  return `<div class="topbar"><div class="wrap"><span><span class="pulse"></span><b>${T.live}:</b> <span data-i18n="alert">${T.alert}</span> <a href="elnino.html">→</a></span>
  <span>County Government of Garissa · Directorate of ICT & E-Government · <a href="https://gis.garissa.go.ke/portal/home/" target="_blank" rel="noopener">County GIS Portal</a></span></div></div>
  <header class="site"><div class="wrap">
   <a class="brand" href="index.html"><img src="assets/img/garissa_logo.png" alt="County Government of Garissa crest"><span><span class="t1">Garissa NBSOS</span><br><span class="t2">LAGHAS TO LIFELINES · 2026</span></span></a>
   <nav class="main" id="mainnav">${nav}</nav>
   <div class="hdr-tools">
     <select class="iconbtn" id="langsel" aria-label="Language"><option value="en">EN</option><option value="so">SO</option><option value="sw">SW</option></select>
     <button class="iconbtn" id="themebtn" title="Toggle light/dark">${theme==='dark'?'☀':'☾'}</button>
     <button class="iconbtn burger" id="burger" aria-label="Menu">☰</button>
   </div></div></header>`;}
function footer(){
  return `<footer class="site"><div class="wrap"><div class="cols">
   <div><div class="brand" style="color:#fff"><img src="assets/img/garissa_logo.png" alt=""><span><span class="t1">Garissa NBSOS Platform</span><br><span class="t2" style="color:#9fb5bf">Nature-Based Solutions Opportunity Scan</span></span></div>
   <p class="small" style="margin-top:12px">An open-science decision-support platform of the County Government of Garissa for the GFDRR / World Bank NBSOS Scale-Up (University of Turku, ESA) — turning flash floods on laghas into water security, and El Niño risk into early action.</p>
   <p class="small">Built on open data: UNOSAT, SRTM, HydroSHEDS, WorldPop, ECMWF, NOAA GFS, GloFAS, OpenStreetMap.</p></div>
   <div><h4>Explore</h4><ul>${PAGES.slice(0,5).map(([h,k])=>`<li><a href="${h}">${FULL[k]}</a></li>`).join('')}</ul></div>
   <div><h4>Learn & act</h4><ul>${PAGES.slice(5).map(([h,k])=>`<li><a href="${h}">${FULL[k]}</a></li>`).join('')}</ul></div>
   <div><h4>Emergency contacts</h4><ul><li>Kenya Red Cross toll-free: <b>1199</b></li><li>Police / emergency: <b>999 / 112</b></li><li>KMD Garissa: cdmgarissa@meteo.go.ke</li><li>County GIS: gis@garissa.go.ke</li><li><a href="https://meteo.go.ke" target="_blank" rel="noopener">Kenya Meteorological Department</a></li><li><a href="https://www.ndma.go.ke" target="_blank" rel="noopener">NDMA early warning</a></li></ul></div>
   </div><div class="legal"><span>© 2026 County Government of Garissa · Open data under original licences (see Open Science page) · Code: MIT</span><span>NBSOS results are strategic, early-stage decision support — not engineering design. Validate on the ground.</span></div></div></footer>`;}
document.addEventListener('DOMContentLoaded',()=>{
  const h=document.getElementById('site-header'); if(h) h.outerHTML=header();
  const f=document.getElementById('site-footer'); if(f) f.outerHTML=footer();
  const setH=()=>{const hs=document.querySelector('header.site');if(hs)document.documentElement.style.setProperty('--hdrh',(hs.getBoundingClientRect().bottom+window.scrollY)+'px');};setH();addEventListener('resize',setH);
  const ls=document.getElementById('langsel'); if(ls){ls.value=lang;ls.onchange=()=>{store.set('nbsos-lang',ls.value);location.reload();};}
  const tb=document.getElementById('themebtn'); if(tb) tb.onclick=()=>{const t=document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark';document.documentElement.setAttribute('data-theme',t);store.set('nbsos-theme',t);tb.textContent=t==='dark'?'☀':'☾';document.dispatchEvent(new CustomEvent('themechange',{detail:t}));};
  const bg=document.getElementById('burger'); if(bg) bg.onclick=()=>document.getElementById('mainnav').classList.toggle('open');
  // reveal
  const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}}),{threshold:.08});
  document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
  // counters
  const co=new IntersectionObserver(es=>es.forEach(e=>{if(!e.isIntersecting)return;const el=e.target;co.unobserve(el);
    const end=parseFloat(el.dataset.count);const dec=+(el.dataset.dec||0);const suf=el.dataset.suffix||'';const pre=el.dataset.prefix||'';const t0=performance.now();
    const step=t=>{const p=Math.min(1,(t-t0)/1400);const v=end*(1-Math.pow(1-p,3));el.textContent=pre+v.toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec})+suf;if(p<1)requestAnimationFrame(step)};requestAnimationFrame(step);}),{threshold:.4});
  document.querySelectorAll('[data-count]').forEach(el=>co.observe(el));
  // sortable tables
  document.querySelectorAll('table.data.sortable').forEach(makeSortable);
  // AI-generated image swap (assets/generated/manifest.json written by server.py / generate_images.py)
  fetch('assets/generated/manifest.json',{cache:'no-store'}).then(r=>r.ok?r.json():{}).then(m=>{
    document.querySelectorAll('[data-gen-key]').forEach(el=>{const k=el.dataset.genKey;if(m[k]){if(el.tagName==='IMG')el.src=m[k].file+'?v='+Date.parse(m[k].generated);else el.style.backgroundImage=`url(${m[k].file})`;el.dataset.generated='1';}});
  }).catch(()=>{});
  // lightbox
  const lb=document.createElement('div');lb.className='lightbox';lb.innerHTML='<div><img alt=""><div class="cap"></div></div>';document.body.appendChild(lb);
  lb.onclick=()=>lb.classList.remove('open');
  document.querySelectorAll('img.zoom, .gallery img').forEach(im=>im.addEventListener('click',()=>{lb.querySelector('img').src=im.src;lb.querySelector('.cap').textContent=im.alt||'';lb.classList.add('open');}));
  // chatbot
  const s=document.createElement('script');s.src='js/chatbot.js';document.body.appendChild(s);
});
function makeSortable(tbl){
  tbl.querySelectorAll('th').forEach((th,i)=>{th.title='Sort';th.addEventListener('click',()=>{
    const tb=tbl.tBodies[0];const rows=[...tb.rows];const asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';
    rows.sort((a,b)=>{const x=a.cells[i].dataset.v??a.cells[i].innerText,y=b.cells[i].dataset.v??b.cells[i].innerText;const nx=parseFloat(String(x).replace(/[, ]/g,'')),ny=parseFloat(String(y).replace(/[, ]/g,''));
      return (isNaN(nx)||isNaN(ny)?String(x).localeCompare(String(y)):nx-ny)*(asc?1:-1)});rows.forEach(r=>tb.appendChild(r));});});
}
window.NBSOS={makeSortable,fmt:(n,d=0)=>Number(n).toLocaleString('en-US',{maximumFractionDigits:d}),
  pill:(v)=>{const c={'Very High':'p-vh','High':'p-h','Moderate':'p-m','Medium':'p-m','Low':'p-l'}[v]||'p-na';return `<span class="pill ${c}">${v}</span>`},
  loadStats:()=>fetch('data/stats.json').then(r=>r.json())};
})();
