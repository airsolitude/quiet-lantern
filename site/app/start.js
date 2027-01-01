
chrome();
route(location.hash,false);
setInterval(clocks,30000);setInterval(status,60000);
addEventListener("online",status);addEventListener("offline",status);
/* Offline copy (sw.js): the page and its latest data stay in this browser, so it opens without internet */
/* Stay safe guide: fetched after the page (not in its first load), kept offline by sw.js */
if(document.readyState==="complete")loadGuide();else addEventListener("load",loadGuide);
if("serviceWorker" in navigator&&window.isSecureContext)addEventListener("load",()=>{navigator.serviceWorker.register("sw.js").catch(()=>{});
  /* The Persian font arrived before the offline copy took over the page: keep it with the copy (from the browser cache, no new download) */
  const fu=new URL("vendor/vazirmatn-fa.woff2",location.href).href;
  if(window.caches&&performance.getEntriesByName(fu).length)caches.open("ql-2").then(c=>c.match(fu).then(m=>m||c.add(fu))).catch(()=>{});});
/* Render the other sections in idle time, so switching is instant and find-in-page reaches them */
(window.requestIdleCallback||(f=>setTimeout(f,300)))(()=>["overview","reports","news","about"].forEach(ensure));
/* New data: check every 5 min and when the tab becomes visible. Reload by itself only when the reader is idle
   at the top with no search, filter, zoom or open map; otherwise show a refresh button and keep their place. */
let LASTACT=Date.now();["pointerdown","keydown","wheel","touchstart"].forEach(ev=>addEventListener(ev,()=>LASTACT=Date.now(),{passive:true}));
async function checkNew(){if(document.visibilityState!=="visible")return;
  try{const r=await fetch("data/version.json?t="+Date.now(),{cache:"no-store"});if(!r.ok)return;const v=await r.json();
    if(!v.generated||new Date(v.generated)<=new Date(D.generated))return;
    const busy=Date.now()-LASTACT<180000||scrollY>200||$("q").value||FILTER||SFILTER||HC.zoomed||root.dataset.tab==="map"||document.querySelector(".leaflet-popup");
    if(busy)$("newdata").hidden=false;else location.reload();}catch(e){}}
$("newdata").onclick=()=>location.reload();
setInterval(checkNew,300000);document.addEventListener("visibilitychange",checkNew);
