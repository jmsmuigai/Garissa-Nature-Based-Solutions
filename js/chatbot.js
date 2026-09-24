/* Garissa NBSOS multilingual assistant (English · Af-Soomaali · Kiswahili)
   Talks to the local server.py AI gateway (/api/chat) — the Gemini key stays on the server.
   Offline fallback: built-in FAQ so the widget still helps without internet / AI. */
(function(){
if(document.getElementById('nbsos-chat-btn')) return;
const L={
 en:{hi:"Hello! I'm the Garissa NBSOS assistant. Ask me about floods, laghas, El Niño, the Seven Forks dams, water pans or what to do in an emergency.",ph:'Type your question…',send:'Send',
     q:['When will the El Niño rains start in Garissa?','How do we divert lagha flash floods?','Will the Seven Forks dams spill?','What should my family do before floods?']},
 so:{hi:"Salaan! Waxaan ahay kaaliyaha NBSOS ee Garissa. I weydii daadadka, laghaska, El Niño, biyo-xireenada Seven Forks, balliyada biyaha ama waxa la sameeyo xaalad degdeg ah.",ph:'Qor su\'aashaada…',send:'Dir',
     q:['Goorma ayuu roobka El Niño ka bilaabmayaa Garissa?','Sidee loo leexiyaa daadka laghaska?','Biyo-xireenada Seven Forks ma buuxsamayaan?','Maxay qoyskaygu sameeyaan daadka ka hor?']},
 sw:{hi:"Habari! Mimi ni msaidizi wa NBSOS Garissa. Niulize kuhusu mafuriko, laga, El Niño, mabwawa ya Seven Forks, mabwawa madogo ya maji au cha kufanya wakati wa dharura.",ph:'Andika swali lako…',send:'Tuma',
     q:['Mvua za El Niño zitaanza lini Garissa?','Tunawezaje kuelekeza mafuriko ya laga?','Je, mabwawa ya Seven Forks yatafurika?','Familia yangu ifanye nini kabla ya mafuriko?']}};
let lang=(window.NBSOS_LANG||'en'); let hist=[];
const FAQ=[
 {k:/start|onset|when.*rain|lini|goorma|bilaab|anza/i,en:"KMD expects OND 2026 rains to start in Garissa in the 2nd–3rd week of October 2026, with the wettest period in October–November. NOAA reports a very strong El Niño (>90% chance). Check the El Niño Watch page for the live ECMWF vs GFS forecast.",
  so:"KMD waxay filaysaa in roobabka Okt–Dis 2026 ay Garissa ka bilaabmaan toddobaadka 2aad–3aad ee Oktoobar 2026, iyadoo ugu badan Oktoobar–Nofeembar. NOAA waxay sheegtay El Niño aad u xoog badan (>90%). Eeg bogga El Niño Watch si aad u aragto saadaasha tooska ah.",
  sw:"KMD inatarajia mvua za Okt–Des 2026 kuanza Garissa wiki ya 2–3 ya Oktoba 2026, zikiwa nyingi zaidi Oktoba–Novemba. NOAA inaripoti El Niño yenye nguvu sana (>90%). Angalia ukurasa wa El Niño Watch kwa utabiri wa moja kwa moja."},
 {k:/divert|diversion|lagha|laga|leexi|elekeza/i,en:"Divert lagha flash floods BEFORE they reach homes and farms: build a low stone/gabion weir at the off-take, dig a grass-lined canal leading away from settlements to a water pan, hafir or flood-spreading area, then plant vetiver and native trees along it. The Map Dashboard shows 76 candidate sites and 48 indicative diversion channels.",
  so:"Daadka laghaska leexi intaanu gaarin guryaha iyo beeraha: dhis biyo-celiye yar oo dhagax/gabion ah, qod kanaal cawska lagu beeray oo ka fog deegaanka, una gudbiya balli biyo, hafir ama goob daad-kala-firdhin, kadibna ku beer vetiver iyo geedo dhaqameed. Khariidaddu waxay muujinaysaa 76 goobood oo la soo jeediyay.",
  sw:"Elekeza mafuriko ya laga KABLA hayajafika makazi na mashamba: jenga kizuizi kidogo cha mawe/gabion, chimba mfereji wenye nyasi unaoelekea mbali na makazi hadi bwawa dogo, hafir au eneo la kusambaza maji, kisha panda vetiver na miti asilia. Ramani inaonyesha maeneo 76 yanayopendekezwa."},
 {k:/seven|forks|masinga|kiambere|dam|biyo-xir|bwawa/i,en:"The Seven Forks cascade (Masinga, Kamburu, Gitaru, Kindaruma, Kiambere) was reported near full capacity in 2026. When heavy rain falls on Mt Kenya and the Aberdares the dams spill; the flood wave travels ≈323 km from Kiambere and reaches Garissa in about 2.5–5 days. Watch KenGen/NDMA alerts and move away from the riverbank early.",
  so:"Biyo-xireenada Seven Forks (Masinga, Kamburu, Gitaru, Kindaruma, Kiambere) waxaa la sheegay inay ku dhow yihiin buuxsami 2026. Marka roob culus ku da'o Buur Kenya iyo Aberdares way buux-dhaafaan; mawjadda daadku waxay socotaa ≈323 km waxayna Garissa gaartaa 2.5–5 maalmood gudahood. Ka fogow webiga goor hore.",
  sw:"Mabwawa ya Seven Forks (Masinga, Kamburu, Gitaru, Kindaruma, Kiambere) yaliripotiwa kukaribia kujaa 2026. Mvua kubwa ikinyesha Mlima Kenya na Aberdares mabwawa hufurika; wimbi la maji husafiri ≈km 323 kutoka Kiambere na kufika Garissa baada ya siku 2.5–5. Ondoka kando ya mto mapema."},
 {k:/before|prepare|family|ka hor|diyaar|kabla|jiandae|emergency|degdeg|dharura/i,en:"Before floods: know your nearest evacuation site; move food, seed and documents high; store clean water and chlorine tablets; vaccinate livestock (RVF); clear drains; never cross flowing laghas. Emergency: Kenya Red Cross 1199, Police 999/112.",
  so:"Daadka ka hor: ogow goobta aad u qaxayso; kor u qaad cuntada, abuurka iyo dukumentiyada; kaydi biyo nadiif ah iyo kaniiniyada koloriinta; tallaal xoolaha (RVF); nadiifi biyo-mareenada; ha ka gudbin lagha socda. Degdeg: Red Cross 1199, Booliska 999/112.",
  sw:"Kabla ya mafuriko: jua kituo chako cha uokoaji; hifadhi chakula, mbegu na hati mahali pa juu; weka maji safi na vidonge vya klorini; chanja mifugo (RVF); safisha mitaro; usivuke laga linalotiririka. Dharura: Msalaba Mwekundu 1199, Polisi 999/112."}];
const esc=s=>String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const md=s=>esc(s).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/^\s*[-*•]\s+/gm,'• ');
const btn=document.createElement('button');btn.id='nbsos-chat-btn';btn.title='Ask the NBSOS assistant (EN · SO · SW)';
btn.innerHTML='<img src="assets/img/garissa_logo.png" alt=""><span class="dot"></span>';
const box=document.createElement('div');box.id='nbsos-chat';box.setAttribute('role','dialog');
box.innerHTML=`<div class="hd"><img src="assets/img/garissa_logo.png" alt=""><div><div class="t">NBSOS Assistant</div><div class="s" id="chat-status">AI · English · Af-Soomaali · Kiswahili</div></div>
 <div class="langs">${['en','so','sw'].map(l=>`<button data-l="${l}" class="${l===lang?'on':''}">${l.toUpperCase()}</button>`).join('')}</div></div>
 <div class="msgs" id="chat-msgs"></div><div class="quick" id="chat-quick"></div>
 <form id="chat-form"><input class="input" id="chat-in" autocomplete="off"><button class="btn cool sm" id="chat-send">Send</button></form>`;
document.body.appendChild(btn);document.body.appendChild(box);
const msgs=box.querySelector('#chat-msgs');
function add(role,html,src){const d=document.createElement('div');d.className='msg '+(role==='me'?'me':'bot');d.innerHTML=html+(src?`<span class="src">${src}</span>`:'');msgs.appendChild(d);msgs.scrollTop=msgs.scrollHeight;return d;}
function setLang(l){lang=l;box.querySelectorAll('.langs button').forEach(b=>b.classList.toggle('on',b.dataset.l===l));box.querySelector('#chat-in').placeholder=L[l].ph;box.querySelector('#chat-send').textContent=L[l].send;
  box.querySelector('#chat-quick').innerHTML=L[l].q.map(q=>`<button type="button">${q}</button>`).join('');box.querySelectorAll('#chat-quick button').forEach(b=>b.onclick=()=>ask(b.textContent));}
box.querySelectorAll('.langs button').forEach(b=>b.onclick=()=>{setLang(b.dataset.l);add('bot',md(L[b.dataset.l].hi));});
btn.onclick=()=>{box.classList.toggle('open');if(!msgs.children.length)add('bot',md(L[lang].hi));};
setLang(lang);
let aiOK=null;fetch('/api/status').then(r=>r.json()).then(s=>{aiOK=s.ai;box.querySelector('#chat-status').textContent=s.ai?'Gemini AI online · EN · SO · SW':'Offline FAQ mode (add GEMINI_API_KEY to .env)';}).catch(()=>{aiOK=false;box.querySelector('#chat-status').textContent='Offline FAQ mode — run server.py for AI';});
function offline(q){const f=FAQ.find(x=>x.k.test(q));return f?(f[lang]||f.en):({en:'I could not reach the AI service. Try the quick questions, or open the Community Manual and El Niño Watch pages. Emergency: Kenya Red Cross 1199.',so:'Adeegga AI lama heli karo. Isku day su\'aalaha degdegga ah ama fur Buugga Bulshada. Degdeg: Red Cross 1199.',sw:'Siwezi kufikia huduma ya AI. Jaribu maswali ya haraka au fungua Mwongozo wa Jamii. Dharura: Msalaba Mwekundu 1199.'}[lang]);}
async function ask(q){if(!q.trim())return;add('me',esc(q));hist.push({role:'user',content:q});
  const t=add('bot','<span class="typing"><i></i><i></i><i></i></span>');
  try{if(aiOK===false)throw 0;const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:hist,lang})});
    const j=await r.json();if(!r.ok||!j.reply)throw new Error(j.error||'no reply');t.innerHTML=md(j.reply)+`<span class="src">Gemini · ${j.model}</span>`;hist.push({role:'assistant',content:j.reply});}
  catch(e){const a=offline(q);t.innerHTML=md(a)+'<span class="src">Offline knowledge base</span>';hist.push({role:'assistant',content:a});}
  msgs.scrollTop=msgs.scrollHeight;}
box.querySelector('#chat-form').onsubmit=e=>{e.preventDefault();const i=box.querySelector('#chat-in');const v=i.value;i.value='';ask(v);};
window.NBSOSChat={open:(q)=>{box.classList.add('open');if(!msgs.children.length)add('bot',md(L[lang].hi));if(q)ask(q);}};
})();
