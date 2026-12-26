/* Everything re-renders on a language change; panels not yet opened render when first opened */
function render(){chrome();DONE.forEach(n=>PANELS[n]());if(MAP)MAP.lang();flLayer(true);fitMap();}
document.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{if(LANG===b.dataset.l)return;LANG=b.dataset.l;localStorage.setItem("utm_lang",LANG);render();});
$("feedmore").onclick=()=>{FEEDN+=30;feed();};
$("stmore").onclick=()=>{STN+=20;news();};
const onChip=e=>{const c=e.target.closest(".chip");if(!c)return;if(c.dataset.fl!=null){FL.on=!FL.on;chips();flLayer();return;}FILTER=c.dataset.f||null;FEEDN=15;chips();feed();};
$("chips").onclick=onChip;$("mchips").onclick=onChip;$("flc").onclick=onChip;
$("stchips").onclick=e=>{const c=e.target.closest(".chip");if(c){SFILTER=c.dataset.f||null;STN=10;news();}};
document.addEventListener("click",e=>{const li=e.target.closest(".rep[data-k]");if(li&&!e.target.closest("a"))showOnMap(+li.dataset.k);});
let qt;$("q").addEventListener("input",()=>{clearTimeout(qt);qt=setTimeout(()=>{FEEDN=15;feed();},120);});
function setFull(f){const el=$("mapc");el.classList.toggle("full",f);document.body.style.overflow=f?"hidden":"";
  $("mapfull").setAttribute("aria-pressed",f);if(MAP)setTimeout(()=>MAP.m.invalidateSize(),60);}
$("mapfull").onclick=()=>{const f=!$("mapc").classList.contains("full");
  if(f){setFull(true);history.pushState({utmFull:1},"");}else if(history.state&&history.state.utmFull)history.back();else setFull(false);};
addEventListener("popstate",()=>{if($("mapc").classList.contains("full"))setFull(false);});
addEventListener("keydown",e=>{if(e.key==="Escape"&&$("mapc").classList.contains("full"))$("mapfull").click();});

/* Sidebar: closed until the reader opens it with the button at the start of the header. On wide screens it stays as
   they left it (kept in this browser); on narrower ones it opens over the page and closes on a choice, Escape or a tap outside.
   Closed, the sections stay in the header (wide, tablet) or the tab bar at the bottom (phone) */
const WIDE=matchMedia("(min-width:1000px)");
function syncSide(){const on=root.dataset.side==="on",b=$("sbt"),l=t(on?"side_hide":"side_show");
  b.setAttribute("aria-expanded",on);b.setAttribute("aria-label",l);b.title=l;$("scrim").hidden=!(on&&!WIDE.matches);tabsSel();}
function setSide(on,user){if(on)root.dataset.side="on";else delete root.dataset.side;
  if(user&&WIDE.matches)localStorage.setItem("utm_side",on?"on":"off");syncSide();fitMap();}
$("sbt").onclick=()=>{const on=root.dataset.side!=="on";setSide(on,true);
  if(on&&!WIDE.matches){const s=document.querySelector(".tab[aria-selected=true]");if(s)s.focus();}};
$("scrim").onclick=()=>setSide(false);
$("tabs").addEventListener("click",e=>{if(e.target.closest("[role=tab]")&&root.dataset.side==="on"&&!WIDE.matches)setSide(false);});
addEventListener("keydown",e=>{if(e.key==="Escape"&&root.dataset.side==="on"&&!WIDE.matches){setSide(false);$("sbt").focus();}});
WIDE.addEventListener?.("change",()=>setSide(WIDE.matches&&localStorage.getItem("utm_side")==="on"));

/* Share: the system share sheet where there is one, else copy the link; if that is not allowed, a sheet with the link */
const shareURL=()=>location.origin+location.pathname+(root.dataset.tab==="overview"?"":"#"+root.dataset.tab);
$("share").onclick=async()=>{const b=$("share"),url=shareURL();
  if(navigator.share){try{await navigator.share({title:document.title,url});}catch(e){}return;}
  try{await navigator.clipboard.writeText(url);b.textContent=t("copied");setTimeout(()=>b.textContent=t("share"),2500);}catch(e){openSheet("share");}};
/* "Find reports near you" opens Reports with the search field ready */
$("findplace").addEventListener("click",()=>requestAnimationFrame(()=>$("q").focus()));

/* Appearance: Auto follows the system; Light or Dark is the reader's choice, kept in this browser.
   The script in the head applies it before the first paint */
const THM=["auto","light","dark"],THC={light:"#ecebe7",dark:"#1c1d20"};
const themeNow=()=>root.dataset.theme||"auto";
function syncTheme(){const v=themeNow();document.querySelectorAll("[data-th]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.th===v));}
function setTheme(v){if(v==="light"||v==="dark"){root.dataset.theme=v;localStorage.setItem("utm_theme",v);}else{delete root.dataset.theme;localStorage.removeItem("utm_theme");v="auto";}
  document.querySelectorAll("meta[name=theme-color]").forEach((m,i)=>m.content=v==="auto"?(i?THC.dark:THC.light):THC[v]);
  syncTheme();if(HC.u)drawHist();}
document.addEventListener("click",e=>{const b=e.target.closest("[data-th]");if(b)setTheme(b.dataset.th);});
const themeSeg=()=>`<div class="seg" role="group" aria-label="${esc(t("th_aria"))}">${THM.map(v=>`<button data-th="${v}">${t("th_"+v)}</button>`).join("")}</div>`;

/* Sheet: the secondary text of each card, opened only when the reader asks for it with an info button */
let SHEET=null;
const P=s=>`<p>${s}</p>`;
const INFO={
  theme:()=>({h:t("th_aria"),b:themeSeg()}),
  data:()=>{const n=new Date(),I=S.ind||{},st=S.st||"live";
    return {h:t("data_h"),b:P(`<b>${t(st)}.</b> ${t(st+"_d")}`)+
      P(`${t("updated")}: ${fmtTime(S.generated,{day:"numeric",month:"short",...HM})} ${t("irst")}${SEP()}${ago(S.generated)}`)+
      ($("sigsum").textContent?P(esc($("sigsum").textContent)):"")+
      (S.ind&&!I.evac24&&!I.notam24?P(t("n_none")):"")+
      P(`${dateNow(n)}${SEP()}${t("irst")} <bdi>${clockAt("Asia/Tehran",n)}</bdi>${SEP()}UTC <bdi>${clockAt("UTC",n)}</bdi>`)};},
  sig:()=>({h:t("sig_h"),b:`<ul>${(D.signals||[]).map(g=>`<li><b>${t("s_"+g.id)}</b>: ${sv(g)}${SEP()}${stl(g)}<br><span class="dim">${esc(sb(g))}</span></li>`).join("")}</ul>`+P(t("sig_note"))+`<p class="dim">${t("sig_src")}</p>`}),
  odds:()=>({h:t("odds_h"),b:`<ul>${D.odds.map(r=>`<li><a href="${esc(r.url)}" target="_blank" rel="noopener">${pairName(r.pair)}, ${t(r.horizon==="week"?"d7":"d30")}: ${pct(r.pct)}</a><br><span class="dim">${t("by")} ${r.deadline_iso?fmtTime(r.deadline_iso,{day:"numeric",month:"short",year:"numeric"}):esc(r.deadline)}</span></li>`).join("")}</ul>`+P(t("odds_note"))+`<p class="dim">${t("odds_src")}</p>`}),
  hist:()=>({h:t("hist_h"),b:P(t("hist_note"))}),
  share:()=>({h:t("share_h"),b:P(t("share_note"))+`<p><input class="search" readonly dir="ltr" value="${esc(shareURL())}" aria-label="${esc(t("share_h"))}" onfocus="this.select()"></p>`}),
  map:()=>({h:t("map_h"),b:P(esc($("mapalt").textContent))+(D.has_map?`<p><a href="map.html" download="quiet_lantern_map.html">${t("map_dl")}</a></p>`:"")}),
  fl:()=>({h:t("fl_h"),b:(FL.data&&FL.data.fetched_utc?P(t("fl_upd",{t:fmtTime(FL.data.fetched_utc,HM)+" "+t("irst")})):"")+P(t("fl_note"))+P(t("fl_credit")+".")}),
  ai:()=>({h:t("ai_h"),b:P(esc(t("ai_note",{m:D.ai_model||""})))+`<p class="dim">${t("ai_src")}</p>`}),
  st:()=>({h:t("st_h"),b:P(t("st_note"))})
};
function fillSheet(){const c=INFO[SHEET]();$("sh-h").textContent=c.h;$("shb").innerHTML=c.b;syncTheme();}
function openSheet(k){if(!INFO[k])return;SHEET=k;fillSheet();const d=$("sheet");if(!d.open)d.showModal();}
document.addEventListener("click",e=>{const b=e.target.closest("[data-info]");if(b)openSheet(b.dataset.info);});
$("sheet").addEventListener("close",()=>{SHEET=null;});
$("sheet").addEventListener("click",e=>{const d=$("sheet");if(e.target===d){const r=d.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}});
$("shx").onclick=()=>$("sheet").close();
$("shb").addEventListener("click",e=>{if(e.target.closest('a[href^="#"]'))$("sheet").close();});
/* Sources: the source lines of a news card show only when the reader turns them on */
document.addEventListener("click",e=>{const b=e.target.closest(".srct");if(!b)return;const p=b.closest(".panel"),on=!p.classList.contains("src-on");
  p.classList.toggle("src-on",on);b.setAttribute("aria-pressed",on);});

