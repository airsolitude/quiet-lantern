/* Stay safe. The guide (safe/guide.json) loads after the page and is kept by the offline copy (sw.js).
   Safe places from OpenStreetMap (safe/index.json, then safe/p/<province>.json) load only when the map layer is on
   or "near me" is used, and are kept offline once loaded. The location comes from the device and is used only on it:
   it is never sent anywhere (the distance is worked out here, in the browser). */
const SAFE={g:null,idx:null,prov:{},on:false,group:null,me:null,near:null,busy:false};
const SPC={h:"#c4314b",c:"#c25e12",f:"#0b7f86",m:"#2f63c6",o:"#3b8a2e"},SPT=["h","c","f","m","o"];
const spName=r=>(LANG==="fa"?r[3]||r[4]:r[4]||r[3])||t("sp_unnamed");
const spType=k=>T[LANG].sp_t[k];
function guide(){const G=SAFE.g&&SAFE.g[LANG],box=$("guide");if(!box)return;
  if(!G){box.innerHTML=SAFE.gfail?"":`<p class="msg">${t("loading")}</p>`;return;}
  $("safen").textContent=G.nums;
  box.innerHTML=`<p class="gi">${esc(G.intro)}</p>`+G.sec.map(s=>`<details class="gsec" id="safe-${s.id}"><summary>${esc(s.h)}</summary><div class="body"><ul>${s.li.map(x=>`<li>${esc(x)}</li>`).join("")}</ul></div></details>`).join("");
  $("safesrc").textContent=G.src;
  /* While attacks are reported, the first step is open */
  if(S.atk){const d=$("safe-hear");if(d)d.open=true;}}
function loadGuide(){fetch("safe/guide.json").then(r=>r.ok?r.json():null).catch(()=>null).then(g=>{SAFE.g=g;SAFE.gfail=!g;guide();});}
const spIdx=()=>SAFE.idx?Promise.resolve(SAFE.idx):fetch("safe/index.json").then(r=>r.ok?r.json():null).catch(()=>null).then(x=>SAFE.idx=x);
const spProv=f=>SAFE.prov[f]?Promise.resolve(SAFE.prov[f]):fetch("safe/p/"+f+".json").then(r=>r.ok?r.json():null).catch(()=>null).then(x=>{if(x)SAFE.prov[f]=x;return x;});
const inB=(b,la,lo,pad=0)=>la>=b[0]-pad&&la<=b[2]+pad&&lo>=b[1]-pad&&lo<=b[3]+pad;
/* Metres between two points (haversine) */
function dist(a,b,c,d){const R=6371e3,r=Math.PI/180,x=Math.sin((c-a)*r/2)**2+Math.cos(a*r)*Math.cos(c*r)*Math.sin((d-b)*r/2)**2;return 2*R*Math.asin(Math.sqrt(x));}
const fmtD=m=>m<1000?t("sp_m",{n:num(Math.round(m/10)*10)}):t("sp_km",{n:NF[LANG].format(Math.round(m/100)/10)});
/* Map layer: hollow rings (reports are filled dots), one colour per kind; drawn for the provinces in view from zoom 8 */
function spPop(r){const d=SAFE.me?dist(SAFE.me[0],SAFE.me[1],r[0],r[1]):null;
  return `<div class="pop" dir="${LANG==="fa"?"rtl":"ltr"}"><b>${esc(spType(r[2]))}</b><bdi>${esc(spName(r))}</bdi>${d!=null?`<div class="m">${fmtD(d)}</div>`:""}</div>`;}
function spDraw(){if(!MAP||!SAFE.group)return;const m=MAP.m,L_=window.L,z=m.getZoom();SAFE.group.clearLayers();
  $("spz").hidden=!SAFE.on||z>=8;if(!SAFE.on||z<8)return;
  const b=m.getBounds(),bb=[b.getSouth(),b.getWest(),b.getNorth(),b.getEast()];
  spIdx().then(ix=>{if(!ix)return;const want=ix.p.filter(p=>p.b[0]<=bb[2]&&p.b[2]>=bb[0]&&p.b[1]<=bb[3]&&p.b[3]>=bb[1]);
    Promise.all(want.map(p=>spProv(p.f))).then(ps=>{SAFE.group.clearLayers();ps.forEach(p=>p&&p.t.forEach(r=>{if(!inB(bb,r[0],r[1],.02))return;
      if(r[2]==="c"&&z<11)return; /* clinics only close up, so hospitals stand out */
      SAFE.group.addLayer(L_.circleMarker([r[0],r[1]],{radius:z>=12?6:4.5,color:SPC[r[2]],weight:2,fillColor:cssv("--bg-cell"),fillOpacity:1,renderer:MAP.ren}).bindPopup(()=>spPop(r),{maxWidth:260}));}));
      /* your position, when "near me" found it (kept only in this page) */
      if(SAFE.me)SAFE.group.addLayer(L_.circleMarker(SAFE.me,{radius:7,color:"#fff",weight:2.5,fillColor:cssv("--accent"),fillOpacity:1,interactive:false,renderer:MAP.ren}));});});}
function spLayer(on){SAFE.on=on;if(!MAP){chips();return;}const m=MAP.m;
  if(!SAFE.group){SAFE.group=window.L.layerGroup();m.on("moveend",()=>SAFE.on&&spDraw());m.attributionControl.addAttribution('Safe places: © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> (ODbL)');}
  if(on)SAFE.group.addTo(m);else SAFE.group.remove();chips();spLegend();spDraw();}
function spChip(){return `<button class="chip" data-sp="1" aria-pressed="${SAFE.on}"><i class="spi" aria-hidden="true"></i>${t("sp_chip")}</button>`;}
function spLegend(){const el=$("spleg");if(!el)return;el.hidden=!SAFE.on;
  el.innerHTML=SAFE.on?SPT.map(k=>`<span><i style="border-color:${SPC[k]}"></i>${esc(spType(k))}</span>`).join("")+`<small>${t("sp_note")}</small>`:"";}
/* Near me: the device's position, the province files around it, the two closest of each kind */
function nearMe(){if(SAFE.busy)return;const out=$("near");out.hidden=false;
  if(!navigator.geolocation){out.innerHTML=`<li class="empty">${t("sp_noloc")}</li>`;return;}
  SAFE.busy=true;out.innerHTML=`<li class="empty">${t("sp_find")}</li>`;
  navigator.geolocation.getCurrentPosition(p=>{const la=p.coords.latitude,lo=p.coords.longitude;SAFE.me=[la,lo];
    spIdx().then(ix=>{if(!ix){SAFE.busy=false;out.innerHTML=`<li class="empty">${t("sp_fail")}</li>`;return;}
      const want=ix.p.filter(q=>inB(q.b,la,lo,.3));
      if(!want.length){SAFE.busy=false;out.innerHTML=`<li class="empty">${t("sp_out")}</li>`;return;}
      Promise.all(want.map(q=>spProv(q.f))).then(ps=>{SAFE.busy=false;const all=[];ps.forEach(q=>q&&q.t.forEach(r=>all.push([dist(la,lo,r[0],r[1]),r])));
        if(!all.length){out.innerHTML=`<li class="empty">${t("sp_fail")}</li>`;return;}
        const pick=[];["h","m","o","f","c"].forEach(k=>all.filter(x=>x[1][2]===k).sort((a,b)=>a[0]-b[0]).slice(0,k==="c"?1:2).forEach(x=>pick.push(x)));
        SAFE.near=pick;spNear();});});},
    ()=>{SAFE.busy=false;out.innerHTML=`<li class="empty">${t("sp_noloc")}</li>`;},{enableHighAccuracy:false,timeout:15000,maximumAge:300000});}
function spNear(){const out=$("near");if(!SAFE.near||!out)return;
  out.innerHTML=SAFE.near.map(([d,r],i)=>`<li><i style="border-color:${SPC[r[2]]}" aria-hidden="true"></i><div><b>${esc(spType(r[2]))}</b><bdi>${esc(spName(r))}</bdi></div><span class="d">${fmtD(d)}</span>`+
    `<button class="onmap" data-np="${i}" aria-label="${esc(t("onmap_l",{p:spName(r)}))}" title="${esc(t("onmap_l",{p:spName(r)}))}">${PIN}</button></li>`).join("");}
function spShow(i){const x=SAFE.near&&SAFE.near[i];if(!x)return;const r=x[1];selectTab("map",{top:true});
  /* wait for the map, and for its first fit-to-reports zoom to finish (a zoom animation ending later would undo the view) */
  const go=()=>{if(!MAP||MAP.m._animatingZoom){setTimeout(go,200);return;}if(!SAFE.on)spLayer(true);MAP.m.invalidateSize();MAP.m.setView([r[0],r[1]],15);
    setTimeout(()=>window.L.popup({maxWidth:260}).setLatLng([r[0],r[1]]).setContent(spPop(r)).openOn(MAP.m),400);};go();}
$("nearme").addEventListener("click",nearMe);
$("near").addEventListener("click",e=>{const b=e.target.closest("[data-np]");if(b)spShow(+b.dataset.np);});
document.addEventListener("click",e=>{const b=e.target.closest("[data-sp]");if(b)spLayer(!SAFE.on);});
