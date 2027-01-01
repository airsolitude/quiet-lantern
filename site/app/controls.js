/* Everything re-renders on a language change; panels not yet opened render when first opened */
function render(){chrome();DONE.forEach(n=>PANELS[n]());if(MAP)MAP.lang();flLayer(true);fitMap();guide();spNear();spLegend();if(SAFE.on)spDraw();}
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
   they left it (kept in this browser) and the content moves aside; on narrower ones it opens over the page and closes on
   a choice, Escape or a tap outside, and focus returns to the button. Closed, the sections are in the header (wide, tablet)
   or the tab bar at the bottom (phone). It slides in from the leading edge (right in Persian); the content, the header
   items and the glass follow it frame by frame (transform only), or switch at once with Reduce Motion */
const WIDE=matchMedia("(min-width:1000px)"),RM=matchMedia("(prefers-reduced-motion: reduce)");
const EASE="cubic-bezier(.32,.72,0,1)";
function syncSide(){const on=root.dataset.side==="on",b=$("sbt"),l=t(on?"side_hide":"side_show"),ov=on&&!WIDE.matches;
  b.setAttribute("aria-expanded",on);b.setAttribute("aria-label",l);b.title=l;$("scrim").hidden=!ov;
  $("side").inert=!on;$("main").inert=ov;tabsSel();}
function setSide(on,user){const anim=user&&!RM.matches,els=[$("main"),...document.querySelectorAll(".bar>.clock,.bar>.sbt,.bar>.brand")];
  const f=anim?els.map(e=>e.getBoundingClientRect().left):null;
  if(on)root.dataset.side="on";else delete root.dataset.side;
  if(user&&WIDE.matches)localStorage.setItem("utm_side",on?"on":"off");menu(false);syncSide();fitBar();
  if(anim)els.forEach((e,i)=>{const dx=f[i]-e.getBoundingClientRect().left;if(Math.abs(dx)>1)e.animate([{transform:`translateX(${dx}px)`},{transform:"none"}],{duration:420,easing:EASE});});
  if(window.LGB)LGB(600);fitMap();}
$("sbt").onclick=()=>{const on=root.dataset.side!=="on";setSide(on,true);
  if(on&&!WIDE.matches)setTimeout(()=>{const s=document.querySelector(".si[aria-current]")||document.querySelector(".si");if(s)s.focus({preventScroll:true});},60);};
const closeOver=()=>{if(root.dataset.side==="on"&&!WIDE.matches){setSide(false,true);$("sbt").focus({preventScroll:true});}};
$("scrim").onclick=()=>closeOver();
/* A choice in the overlay sidebar closes it; a sheet it opens takes focus from the header button, so focus returns there */
$("side").addEventListener("click",e=>{const x=e.target.closest("a,button:not([data-th]):not([data-l])");if(x)closeOver();});
addEventListener("keydown",e=>{if(e.key!=="Escape")return;if(!$("menu").hidden){menu(false);$("more").focus();return;}
  if(root.dataset.side==="on"&&!WIDE.matches&&!$("sheet").open)closeOver();});
WIDE.addEventListener?.("change",()=>setSide(WIDE.matches&&localStorage.getItem("utm_side")==="on"));
/* Header: re-fit on resize (once per frame) and when the font arrives */
let FB=0;addEventListener("resize",()=>{if(!FB)FB=requestAnimationFrame(()=>{FB=0;fitBar();});},{passive:true});
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fitBar);

/* More menu (narrow headers): Tehran time, appearance and language. Escape or a tap outside closes it, focus returns to its button */
function menu(open){const m=$("menu"),b=$("more");if(open===!m.hidden)return;b.setAttribute("aria-expanded",open);
  if(open){m.hidden=false;const s=m.querySelector("[aria-pressed=true]");if(s)s.focus();}
  else if(RM.matches||!m.animate)m.hidden=true;
  else m.animate([{opacity:1,transform:"none"},{opacity:0,transform:"scale(.96) translateY(-4px)"}],{duration:140,easing:"ease-in"}).onfinish=()=>{if(b.getAttribute("aria-expanded")==="false")m.hidden=true;};}
$("more").onclick=()=>menu($("menu").hidden);
document.addEventListener("pointerdown",e=>{if(!$("menu").hidden&&!e.target.closest("#menu,#more"))menu(false);});
$("menu").addEventListener("focusout",e=>{if(e.relatedTarget&&!e.relatedTarget.closest("#menu,#more"))menu(false);});

/* Share: the system share sheet where there is one, else copy the link; if that is not allowed, a sheet with the link */
const shareURL=()=>location.origin+location.pathname+(root.dataset.tab==="overview"?"":"#"+root.dataset.tab);
const doShare=async b=>{const url=shareURL(),l=b.querySelector("span")||b;
  if(navigator.share){try{await navigator.share({title:document.title,url});}catch(e){}return;}
  try{await navigator.clipboard.writeText(url);l.textContent=t("copied");setTimeout(()=>l.textContent=t("share"),2500);}catch(e){openSheet("share");}};
$("share").onclick=()=>doShare($("share"));$("share2").onclick=()=>doShare($("share2"));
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
/* The new appearance cross-fades in where the browser can (View Transitions); at once with Reduce Motion */
document.addEventListener("click",e=>{const b=e.target.closest("[data-th]");if(!b||b.getAttribute("aria-pressed")==="true")return;
  if(document.startViewTransition&&!RM.matches)document.startViewTransition(()=>setTheme(b.dataset.th));else setTheme(b.dataset.th);});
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
  st:()=>({h:t("st_h"),b:P(t("st_note"))}),
  indep:()=>({h:t("ind_h"),b:P(t("ind"))+P(t("ind_more"))+`<p><a href="#privacy">${t("ind_priv")}</a></p>`}),
  offline:()=>({h:t("side_off"),b:P(t("ind"))+P(t("off_1"))+P(`${t("updated")}: ${fmtTime(S.generated,{day:"numeric",month:"short",...HM})} ${t("irst")}${SEP()}${ago(S.generated)}`)+
    (D.has_map?P(t("off_map"))+`<p><a href="map.html" download="quiet_lantern_map.html">${t("map_dl")}</a></p>`:"")+
    (D.telegram?P(t("off_tg"))+`<p><a href="${esc(D.telegram)}" target="_blank" rel="noopener">${t("l_tg")} <bdi dir="ltr">${esc(D.channel)}</bdi></a></p>`:"")})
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

