let FILTER=null,SFILTER=null,FEEDN=15,STN=10;
const DONE=new Set();
const pct=p=>LANG==="fa"?num(p)+"٪":p+"%";
/* Market odds: red from 50 %, otherwise neutral (amber means only the Elevated level) */
const pcol=p=>p>=50?"var(--red)":"var(--label)";
const rtl=s=>/[\u0600-\u06FF]/.test(s||"");
/* A theme token's current value (the chart and the outline map draw on canvas with the theme's colours) */
const cssv=n=>getComputedStyle(root).getPropertyValue(n).trim();

/* Light and dark follow the system; the chart redraws with the new colors */
matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change",()=>{if(HC.u)drawHist();});

/* Chrome: header, labels, status card, footer */
function chrome(){
  root.lang=LANG;root.dir=LANG==="fa"?"rtl":"ltr";
  boot();
  document.querySelectorAll("[data-h]").forEach(e=>e.innerHTML=T[LANG][e.dataset.h]+(e.dataset.h==="method"?
    [["sig_h","sig_note"],["odds_h","odds_note"],["hist_h","hist_note"],["ind_h","ind_note"],["st_h","st_note"],["fl_h","fl_note"]]
      .map(([h,n])=>`<p><b>${t(h)}.</b> ${t(n)}</p>`).join(""):""));
  document.querySelectorAll("[data-l]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l===LANG));
  $("langg").setAttribute("aria-label",t("lang_aria"));
  const tg=$("stg");tg.closest("li").hidden=!D.telegram;if(D.telegram)tg.href=D.telegram;
  $("mapfull").setAttribute("aria-label",t("full"));
  $("q").placeholder=t("search");
  syncTheme();syncSide();if(SHEET)fillSheet();
  document.title=LANG==="fa"?"سوسو | پایش وضعیت ایران":"Quiet Lantern | Iran situational awareness";
}

/* Overview */
const sgn=v=>v==null?"–":(v>0?"+":v<0?"−":"")+num(Math.abs(v));
const sv=g=>g.id.startsWith("odds")?pct(g.value):num(g.value);
const hm=iso=>fmtTime(iso,HM)+" "+t("irst");
const sb=g=>g.id==="flights"?(g.delayed?t("b_fl_late",{t:hm(g.t)}):g.building||!g.base?t("b_fl_build",{d:num(Math.min(3,g.base_days||0))}):t("b_fl",{d:num(g.base_days),b:num(g.base),r:num(g.ratio==null?0:Math.round(g.ratio*10)/10)}))
    :g.id==="airspace"&&g.flights_drop?t("b_air_fl"):g.id.startsWith("odds")?t("b_odds",{d1:sgn(g.ch1),d7:sgn(g.ch7)}):g.id==="kinetic"?(g.building||!g.ratio?t("b_kin_build",{d:num(g.base_days||0)}):t("b_kin",{b:num(g.base),r:num(Math.round(g.ratio*10)/10)}))
    :g.id==="evac"?t("b_evac"):g.id==="airspace"?t("b_air"):t("b_tone",{d:num(g.deesc),n:num(g.of)});
const stl=g=>g.id==="flights"&&g.delayed?t("st_late"):g.id==="flights"&&g.building&&g.state==="ok"?t("st_build"):t("st_"+g.state);
/* On the card a signal at its normal level shows only its value; the state word appears when it is not normal */
const stShow=g=>g.state!=="ok"||(g.id==="flights"&&g.delayed);
function overview(){
  const SG=D.signals||[],arrow={up:"↑",down:"↓",flat:""};
  $("signals").hidden=!SG.length;
  $("sigs").innerHTML=SG.map(g=>`<li class="sig ${g.state}${g.info?" info":""}"><div><div class="t">${t("s_"+g.id)}</div></div><div class="v">${sv(g)}<small class="tr">${arrow[g.trend]?`<span aria-hidden="true">${arrow[g.trend]}</span><span class="vh">${t("tr_"+g.trend)}</span>`:""}</small></div>${stShow(g)?`<span class="st"><i aria-hidden="true"></i>${stl(g)}</span>`:`<span class="vh">${stl(g)}</span>`}</li>`).join("");
  const pairs={};D.odds.forEach(r=>(pairs[r.pair]=pairs[r.pair]||{})[r.horizon]=r);
  const cell=r=>r?`<a class="meter" href="${esc(r.url)}" target="_blank" rel="noopener"><span class="n" style="color:${pcol(r.pct)}">${pct(r.pct)}</span><span class="track"><span class="fill" style="width:${r.pct}%;background:${pcol(r.pct)}"></span></span></a><div class="od">${t("by")} ${r.deadline_iso?fmtTime(r.deadline_iso,{day:"numeric",month:"short",year:"numeric"}):esc(r.deadline)}</div>`:"–";
  $("odds").innerHTML=Object.keys(pairs).length?`<table class="otable"><tr><th>${t("pair")}</th><th>${t("d7")}</th><th>${t("d30")}</th></tr>`+
    Object.entries(pairs).map(([p,h])=>`<tr><td>${pairName(p)}</td><td class="p" data-lab="${t("d7")}">${cell(h.week)}</td><td class="p" data-lab="${t("d30")}">${cell(h.month)}</td></tr>`).join("")+"</table>"
    :`<div class="empty">${t("odds_na")}</div>`;
  if(HC.u)drawHist();
}

/* Reports: search folds case, Arabic/Persian letter variants, digits, diacritics and ZWNJ; Latin place names also match their Persian names */
const fold=x=>(x||"").toLowerCase().normalize("NFKC")
  .replace(/[\u064A\u0649]/g,"ی").replace(/\u0643/g,"ک").replace(/[\u0623\u0625\u0622]/g,"ا").replace(/\u0629/g,"ه").replace(/\u0624/g,"و")
  .replace(/[\u064B-\u065F\u0670\u0640\u200C\u200D]/g,"")
  .replace(/[\u06F0-\u06F9]/g,c=>c.charCodeAt(0)-0x6F0).replace(/[\u0660-\u0669]/g,c=>c.charCodeAt(0)-0x660)
  .replace(/\s+/g," ");
const HAY=new Map();
function hay(a){let h=HAY.get(a.k);if(h)return h;const pl=(a.place||"").toLowerCase();
  const al=Object.keys(PLACE_FA).filter(k=>new RegExp("(^|[^a-z])"+k+"([^a-z]|$)").test(pl)).map(k=>PLACE_FA[k]).join(" ");
  h=fold([a.place,a.en,a.fa,a.type,a.type_fa,al].join(" "));HAY.set(a.k,h);return h;}
function rows(){const q=fold($("q").value.trim()),terms=q?q.split(" "):[];
  return D.alerts.filter(a=>(!FILTER||a.type===FILTER)&&(!terms.length||terms.every(w=>hay(a).includes(w))));}
function chipsHTML(){return `<button class="chip" data-f="" aria-pressed="${!FILTER}">${t("all")} ${num(D.alerts.length)}</button>`+
  D.by_layer.map(b=>{const c=(D.alerts.find(a=>a.type===b.en)||{}).color||"#8a8f98";
    return `<button class="chip" data-f="${esc(b.en)}" aria-pressed="${FILTER===b.en}"><i style="background:${esc(c)}" aria-hidden="true"></i>${esc(LANG==="fa"?b.fa:typeName({type:b.en}))} ${num(b.n)}</button>`}).join("");}
function chips(){const h=chipsHTML();$("chips").innerHTML=h;$("mchips").innerHTML=h;$("flc").innerHTML=flChip()+spChip();}
function feed(){
  const r=rows(),shown=r.slice(0,FEEDN);
  $("feedmore").hidden=r.length<=FEEDN;$("feedmore").textContent=t("more",{n:num(r.length-FEEDN)});
  $("feed").innerHTML=r.length?shown.map(item).join(""):`<li class="empty">${t("feed_none")}</li>`;
  if(MAP)MAP.filter(r);else mapCount(r);
}
function mapCount(r){const n=r.filter(a=>a.lat!=null).length;$("mapalt").textContent=t("map_alt",{n:num(n)});}
function reports(){chips();feed();}

/* News: key developments, headlines, statements. Text in the other language carries its lang, so screen readers switch voice */
function news(){
  const AI=D.ai||[];$("aibox").hidden=!AI.length;
  $("ai").innerHTML=AI.map(p=>`<li>${LANG==="fa"&&!p.fa?`<span lang="en" dir="ltr">${esc(p.en)}</span>`:esc(LANG==="fa"?p.fa:p.en)}<div class="refs">${p.sources.map(x=>`<a href="${esc(x.link)}" target="_blank" rel="noopener" dir="ltr">${esc(x.source.split(" (")[0])}</a>`).join("")}</div></li>`).join("");
  const SS=D.statements||[],kinds=["official","osint","state_media"].filter(k=>SS.some(x=>x.kind===k));
  $("stchips").innerHTML=SS.length?`<button class="chip" data-f="" aria-pressed="${!SFILTER}">${t("all")} ${num(SS.length)}</button>`+
    kinds.map(k=>`<button class="chip" data-f="${k}" aria-pressed="${SFILTER===k}">${T[LANG].kind[k]} ${num(SS.filter(x=>x.kind===k).length)}</button>`).join(""):"";
  const sall=SS.filter(x=>!SFILTER||x.kind===SFILTER),srows=sall.slice(0,STN);
  $("stmore").hidden=sall.length<=STN;$("stmore").textContent=t("more",{n:num(sall.length-STN)});
  $("st").innerHTML=srows.length?srows.map(n=>`<li><span class="tm">${(Date.now()-new Date(n.t))>864e5?fmtTime(n.t,{day:"numeric",month:"short"})+" ":""}${fmtTime(n.t,{hour:"2-digit",minute:"2-digit",hour12:false})}</span><div dir="${rtl(n.point)?"rtl":"ltr"}"><span class="kd ${esc(n.kind)}">${T[LANG].kind[n.kind]||esc(n.kind)}</span><a class="pt" href="${esc(n.link)}" target="_blank" rel="noopener" lang="${rtl(n.point)?"fa":"en"}">${esc(n.point)}</a><div class="src">${esc(n.source)}${SEP()}${esc(n.affil)}${(n.topics||[]).length?SEP()+n.topics.map(x=>T[LANG].topic[x]||x).join(LANG==="fa"?"، ":", "):""}${SEP()}${ago(n.t)}</div></div></li>`).join("")
    :`<li class="empty">${t("st_none")}</li>`;
  $("hl").innerHTML=D.news.length?D.news.map(n=>`<li><span class="tm">${fmtTime(n.t,{hour:"2-digit",minute:"2-digit",hour12:false})}</span><div dir="${rtl(n.title)?"rtl":"ltr"}"><a href="${esc(n.link)}" target="_blank" rel="noopener" lang="${rtl(n.title)?"fa":"en"}">${esc(n.title)}</a><div class="src">${esc(n.source)}${n.esc?`<span class="tag">${t("esc")}</span>`:""}</div></div></li>`).join("")
    :`<li class="empty">${t("news_none")}</li>`;
}
/* How accurate is this: the walk-forward backtest of the escalation forecast */
function accuracy(){const A=D.forecast,el=$("accb");$("accuracy").hidden=!A||!A.backtest;if(!A||!A.backtest)return;
  const B=A.backtest,M=A.methods||{},sc=(r,k)=>r&&r[k]?`${num(r[k].brier.toFixed(3))}<small>${num(r[k].logloss.toFixed(3))}</small>`:"–";
  const pc=p=>p==null?"–":(LANG==="fa"?num(Math.round(p*100))+"٪":Math.round(p*100)+"%");
  const dt=d=>fmtTime(d+"T12:00:00Z",{day:"numeric",month:"short",year:"numeric"});
  const k7=B["7d"]||{},ev=k7.events_tested||0;
  let h=t("acc_intro",{n:num(A.events||0),k:num(ev),from:k7.from?dt(k7.from):"–"});
  h+=`<h3>${t("acc_t1")}</h3><div class="tw"><table><thead><tr><th>${t("acc_hz")}</th><th>${t("acc_fc")}</th><th>${t("acc_mk")}</th><th>${t("acc_base")}</th></tr></thead><tbody>`+
    ["24h","7d","30d"].map(k=>{const r=B[k]||{},m=M[k]||r.method;return `<tr><td>${t("fc_"+k)}<small>${t("m_"+m)}</small></td><td>${sc(r,m)}</td><td>${sc(r,"market")}</td><td>${sc(r,"base")}</td></tr>`;}).join("")+"</tbody></table></div>";
  const L=A.leads||{},m7=M["7d"]||"blend",ks=Object.keys(L).sort();
  if(ks.length)h+=`<h3>${t("acc_t2")}</h3><div class="tw"><table><thead><tr><th>${t("acc_ev")}</th><th>${t("acc_b7")}</th><th>${t("acc_b3")}</th><th>${t("acc_b1")}</th></tr></thead><tbody>`+
    ks.map(d=>`<tr><td>${dt(d)}</td>`+[7,3,1].map(l=>{const x=L[d][l];return `<td>${x?pc(x[m7])+` <small>(${pc(x.market)})</small>`:"–"}</td>`;}).join("")+"</tr>").join("")+"</tbody></table></div>";
  const C=A.cal||[];
  if(C.length)h+=`<h3>${t("acc_t3")}</h3><div class="tw"><table><thead><tr><th>${t("acc_said")}</th><th>${t("acc_avg")}</th><th>${t("acc_obs")}</th><th>${t("acc_days")}</th></tr></thead><tbody>`+
    C.map(c=>{const [a,b]=c.bin.split("-").map(Number);return `<tr><td>${t("fc_rng2",{a:pc(a),b:pc(Math.min(b,1))})}</td><td>${pc(c.pred)}</td><td>${pc(c.obs)}</td><td>${num(c.n)}</td></tr>`;}).join("")+"</tbody></table></div>";
  el.innerHTML=h+t("acc_notes",{n:num(A.events||0),v:A.verified?dt(A.verified):"–",c:A.checked?dt(A.checked):"–"});}
function about(){
  accuracy();
  $("alinks").innerHTML=`<a href="${esc(D.telegram)}" target="_blank" rel="noopener">${t("l_tg")} <bdi dir="ltr">${esc(D.channel)}</bdi></a><a href="${REPO}" target="_blank" rel="noopener">${t("l_src")}</a><a href="data/active_zones.json">${t("l_rawr")}</a><a href="data/brief.json">${t("l_raw")}</a>`+
    (D.has_map?`<a href="map.html" download="quiet_lantern_map.html">${t("map_dl")}</a>`:"");
}
function mapPanel(){chips();mapCount(rows());flList();}
const PANELS={overview,map:mapPanel,reports,news,about};

/* Sections (tabs). Selection by activation: arrows move focus, Enter or Space opens; the address keeps #section */
function ensure(name){if(!DONE.has(name)){DONE.add(name);PANELS[name]();}}
function selectTab(name,opt={}){
  if(!PANELS[name])name="overview";
  const prev=root.dataset.tab;root.dataset.tab=name;tabsSel();
  document.querySelectorAll("[role=tabpanel]").forEach(p=>p.hidden=p.id!=="p-"+name);
  localStorage.setItem("utm_tab",name);
  if(opt.url!==false){const h=name==="overview"?"":"#"+name;if(location.hash!==h)history.replaceState(history.state,"",location.pathname+location.search+h);}
  ensure(name);
  if(name==="map"){fitMap();loadMap();loadFlights();if(MAP)setTimeout(()=>MAP.m.invalidateSize(),0);}
  if(name==="overview")watchHist();
  if(opt.top&&prev!==name)scrollTo(0,0);
  if(opt.focus)$("t-"+name).focus();
}
$("tabs").addEventListener("click",e=>{const a=e.target.closest("[role=tab]");if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.button)return;e.preventDefault();selectTab(a.dataset.tab,{top:true});});
/* Arrow keys follow the reading direction; up and down also move through the sidebar on wide screens */
$("tabs").addEventListener("keydown",e=>{const tabs=[...document.querySelectorAll("[role=tab]")],i=tabs.indexOf(document.activeElement);if(i<0)return;
  const fwd=root.dir==="rtl"?"ArrowLeft":"ArrowRight",back=root.dir==="rtl"?"ArrowRight":"ArrowLeft";let j=null;
  if(e.key===fwd||e.key==="ArrowDown")j=(i+1)%tabs.length;else if(e.key===back||e.key==="ArrowUp")j=(i-1+tabs.length)%tabs.length;else if(e.key==="Home")j=0;else if(e.key==="End")j=tabs.length-1;
  else if(e.key===" "||e.key==="Enter"){e.preventDefault();selectTab(tabs[i].dataset.tab,{top:true});return;}
  if(j!=null){e.preventDefault();tabs[j].focus();}});
/* In-page links: #section opens that tab, #id inside a section opens the tab, unfolds details and scrolls to it */
function route(h,user){h=(h||"").replace(/^#/,"");
  if(!h)return selectTab(user?"overview":root.dataset.tab,{url:!!user});
  if(PANELS[h])return selectTab(h,{top:user});
  const el=document.getElementById(h),p=el&&(el.closest("[role=tabpanel]")||el.closest("#status")&&$("p-overview"));
  if(!p)return;selectTab(p.id.slice(2),{url:false});if(el.tagName==="DETAILS")el.open=true;
  requestAnimationFrame(()=>el.scrollIntoView({block:"start"}));}
document.addEventListener("click",e=>{const a=e.target.closest('a[href^="#"]');if(!a||a.closest("[role=tablist]")||a.classList.contains("skip"))return;
  e.preventDefault();const h=a.getAttribute("href");if(!PANELS[h.slice(1)])history.replaceState(history.state,"",h);route(h,true);});
addEventListener("hashchange",()=>route(location.hash,true));

