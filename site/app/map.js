/* Map: Leaflet (self-hosted) and tiles load only when the map is opened */
let MAP=null,MAPLOAD=false;
function loadMap(){
  if(MAPLOAD)return;MAPLOAD=true;
  if(!D.alerts.some(a=>a.lat!=null)&&!D.has_flights){$("mapc").querySelector(".msg").textContent=t("map_na");return;}
  const css=document.createElement("link");css.rel="stylesheet";css.href="vendor/leaflet.css";document.head.appendChild(css);
  const s=document.createElement("script");s.src="vendor/leaflet.js";s.async=true;s.onload=initMap;
  s.onerror=()=>{MAPLOAD=false;$("mapc").querySelector(".msg").textContent=t("map_na");};document.head.appendChild(s);
}
function initMap(){
  const L_=window.L,el=$("mapc"),ren=L_.canvas({padding:.4,tolerance:6});
  const m=L_.map(el,{preferCanvas:true,renderer:ren,zoomSnap:1,zoomDelta:1,attributionControl:true,fadeAnimation:false,markerZoomAnimation:false})
    .setView([32.4,53.7],5);
  m.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>');m.attributionControl.getContainer().lang="en";
  /* On a slow or filtered connection the street tiles may not arrive: after a few failures say so, and point to the offline map */
  let terr=0;
  L_.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:18,minZoom:3,keepBuffer:2,updateWhenZooming:false,updateWhenIdle:true,detectRetina:false,
    attribution:'© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>'}).addTo(m)
    .on("tileerror",()=>{if(++terr!==4)return;const n=document.createElement("p");n.className="maperr lg float";n.setAttribute("role","status");
      n.innerHTML=esc(t("map_tiles"))+(D.has_map?` <a href="map.html" download="quiet_lantern_map.html">${t("map_dl")}</a>`:"");el.appendChild(n);baseMap(m);});
  const layer=L_.layerGroup().addTo(m),byK={};
  const pop=a=>`<div class="pop" dir="${LANG==="fa"?"rtl":"ltr"}"><b>${esc(typeName(a))}</b>${esc(placeName(a.place,a.place_fa))}<div>${esc(LANG==="fa"&&a.fa?a.fa:a.en)}</div><div class="m">${fmtTime(a.t,{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit",hour12:false})} ${t("irst")}${a.verified?SEP()+t("verified"):""}</div></div>`;
  D.alerts.forEach(a=>{if(a.lat==null)return;
    const g=[];
    if(a.r)g.push(L_.circle([a.lat,a.lon],{radius:a.r,color:a.color,weight:1,fillOpacity:.12,interactive:false,renderer:ren}));
    const mk=L_.circleMarker([a.lat,a.lon],{radius:a.danger?7:5.5,color:"#fff",weight:1.5,opacity:.95,fillColor:a.color,fillOpacity:.9,renderer:ren});
    mk.bindPopup(()=>pop(a),{maxWidth:300,autoPanPadding:[24,24]});g.push(mk);byK[a.k]={a,g,mk};});
  const pts=Object.values(byK).map(x=>[x.a.lat,x.a.lon]);
  if(pts.length>1)m.fitBounds(pts,{padding:[30,30],maxZoom:7});
  el.querySelector(".msg")?.remove();
  MAP={m,ren,filter(r){layer.clearLayers();r.forEach(a=>{const x=byK[a.k];if(x)x.g.forEach(l=>layer.addLayer(l));});mapCount(r);},
    lang(){m.closePopup();this.filter(rows());},
    show(k){const x=byK[k];if(!x)return;const rm=matchMedia("(prefers-reduced-motion: reduce)").matches;m.invalidateSize();
      if(rm){m.setView([x.a.lat,x.a.lon],Math.max(m.getZoom(),8));x.mk.openPopup();}else{m.flyTo([x.a.lat,x.a.lon],Math.max(m.getZoom(),8),{duration:.6});setTimeout(()=>x.mk.openPopup(),650);}}};
  MAP.filter(rows());
  flLayer();
  if(SAFE.on)spLayer(true);
  if(PENDING!=null){const k=PENDING;PENDING=null;MAP.show(k);}
}
let PENDING=null;
/* Without street tiles: the self-hosted outline map (countries, Iran's provinces, lakes; the offline map's base layer),
   drawn under the report points so they still have a place */
function baseMap(m){fetch("vendor/basemap.json").then(r=>r.ok?r.json():null).catch(()=>null).then(b=>{if(!b)return;const L_=window.L,
    line=cssv("--separator-2"),land=cssv("--bg-cell"),water=cssv("--bg-2"),pane=m.createPane("base");pane.style.zIndex=250;
  const g=(fs,st)=>L_.geoJSON({type:"FeatureCollection",features:fs},{pane:"base",interactive:false,style:st}).addTo(m);
  g(b.countries,f=>({color:line,weight:1,fillColor:f.properties.iso==="IRN"?land:water,fillOpacity:1}));
  g(b.provinces,()=>({color:line,weight:.8,fill:false,dashArray:"3 3"}));g(b.lakes,()=>({stroke:false,fillColor:water,fillOpacity:1}));});}
/* Unusual flights: data/flights.json, published by the hourly job (the browser never calls adsb.lol), loaded with the Map tab */
const FL={data:null,on:true,loading:false,failed:false,group:null,byI:[]};
const flTime=iso=>fmtTime(iso,{hour:"2-digit",minute:"2-digit",hour12:false})+" "+t("irst")+SEP()+dtf(LANG==="fa"?"fa-IR":"en-GB",{timeZone:"UTC",hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date(iso))+" UTC";
const flLate=d=>d&&(d.delayed||!d.fetched_utc||Date.now()-new Date(d.fetched_utc)>72e5);
const flName=f=>f.cs||t("fl_cs");
function flChip(){const d=FL.data;if(!D.has_flights||!d)return "";const n=(d.unusual||[]).length;
  return `<button class="chip" data-fl="1" aria-pressed="${FL.on}"><span class="flm" aria-hidden="true" style="width:9px;height:9px"></span>${t("fl_chip")} ${num(n)}</button>`;}
function loadFlights(){if(FL.data||FL.loading||!D.has_flights)return;FL.loading=true;
  fetch("data/flights.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null).then(d=>{FL.loading=false;
    if(!d){FL.failed=true;flList();return;}FL.data=d;chips();flList();flLayer();});}
function flPop(f){return `<div class="pop" dir="${LANG==="fa"?"rtl":"ltr"}"><b><bdi>${esc(flName(f))}</bdi></b>${esc(T[LANG].fl_why[f.why]||"")}`+
  `<div>${f.type?`<bdi>${esc(f.type)}</bdi>${SEP()}`:""}${t("fl_alt")}: ${f.alt!=null?esc(t("fl_ft",{n:num(f.alt)})):"–"}</div>`+
  `<div class="m">${t("fl_seen")}: ${flTime(f.t)}</div></div>`;}
function flLayer(relang){if(!MAP||!FL.data)return;const L_=window.L,m=MAP.m;
  if(!FL.group){FL.group=L_.layerGroup();m.attributionControl.addAttribution('Flight data: <a href="https://www.adsb.lol/" target="_blank" rel="noopener">adsb.lol</a> (ODbL)');
    const ic=L_.divIcon({className:"",html:'<div class="flm"></div>',iconSize:[10,10],iconAnchor:[5,5]});
    FL.byI=(FL.data.unusual||[]).map(f=>{const mk=L_.marker([f.lat,f.lon],{icon:ic,keyboard:true,title:flName(f),riseOnHover:true});mk.bindPopup(()=>flPop(f),{maxWidth:280});FL.group.addLayer(mk);return mk;});}
  if(relang)m.closePopup();
  if(FL.on)FL.group.addTo(m);else FL.group.remove();}
function flShow(i){const mk=FL.byI[i];if(!MAP||!mk)return;if(!FL.on){FL.on=true;chips();flLayer();}
  $("mapc").scrollIntoView({block:"nearest"});MAP.m.setView(mk.getLatLng(),Math.max(MAP.m.getZoom(),7));mk.openPopup();}
function flList(){const d=FL.data,box=$("flp");if(!D.has_flights){box.hidden=true;return;}box.hidden=false;
  if(!d){$("fll").innerHTML=`<li class="empty">${t(FL.failed?"fl_na":"loading")}</li>`;$("flsub").textContent="";return;}
  const late=flLate(d),U=d.unusual||[];
  $("flsub").textContent=late?t("fl_late"):"";
  $("fll").innerHTML=U.length?U.slice(0,12).map((f,i)=>`<li><div><b><bdi>${esc(flName(f))}</bdi></b> <span class="w">${esc(T[LANG].fl_why[f.why]||"")}</span></div>`+
    `<button data-fi="${i}" aria-label="${esc(t("onmap_l",{p:flName(f)}))}">${t("fl_show")}</button></li>`).join("")
    :`<li class="empty">${t("fl_none")}</li>`;
}
$("fll").addEventListener("click",e=>{const b=e.target.closest("[data-fi]");if(b)flShow(+b.dataset.fi);});
/* The map takes the rest of the screen under the header, status line and filters */
function fitMap(){const el=$("mapc");if(root.dataset.tab!=="map"||el.classList.contains("full"))return;
  const top=el.getBoundingClientRect().top+scrollY,tr=$("tabrow"),tb=tr.getBoundingClientRect(),below=getComputedStyle(tr).position==="fixed"&&tb.top>innerHeight/2?innerHeight-tb.top:0;
  el.style.height=Math.max(320,Math.min(1000,innerHeight-top-below-44))+"px";if(MAP)MAP.m.invalidateSize();}
addEventListener("resize",()=>fitMap());
function showOnMap(k){selectTab("map",{top:true});if(MAP)MAP.show(k);else PENDING=k;}

