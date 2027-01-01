/* Critical path: fills the status card and the latest reports as soon as they are parsed, before the rest of the page arrives */
const T={
 en:{...T0.en,brand:"Quiet Lantern",tagline:"Iran situational awareness",irst:"Tehran",skip:"Skip to content",
  tab_overview:"Overview",tab_map:"Map",tab_reports:"Reports",tab_news:"News",tab_about:"About",tabs_aria:"Sections",lang_aria:"Language",
  sig_h:"Early-warning signals",method_h:"Methodology and sources",l_tg:"Updates on Telegram",more_l:"More options",side_l:"Sidebar",side_fc:"Chance of a new round of strikes",side_fc_l:"Escalation forecast",side_go:"Shortcuts",side_off:"Offline use",side_meth:"Sources and method",side_share:"Share and follow",side_set:"Appearance and language",
  safe_h:"Stay safe",safe_now:"What to do now",safe_near:"Find safe places near me",safe_priv:"Your location is used only on this device to measure distances. It is never sent anywhere.",
  sp_chip:"Safe places",sp_t:{h:"Hospital",c:"Clinic",f:"Pharmacy",m:"Metro station",o:"Open space (park)"},sp_unnamed:"No name on the map",sp_zoom:"Zoom in to see safe places.",
  sp_find:"Finding your position on this device…",sp_noloc:"Your position is not available. Allow location for this page, or turn on Safe places on the map.",sp_fail:"Safe places could not be loaded. They are kept for offline use once loaded while connected.",sp_out:"No safe places data for this position.",
  sp_m:"{n} m",sp_km:"{n} km",sp_note:"From OpenStreetMap (ODbL), which may be incomplete. Metro stations and basements give cover during explosions; parks are open space after an earthquake.",
  ind_s:"Independent, no trackers, no personal data",ind_h:"Independent",ind:"Quiet Lantern is independent and not affiliated with any country, government, party or group. It is not a spy tool, it collects no personal information from you, and it exists only for people's safety.",ind_more:"The page has no accounts, cookies, analytics or trackers. It loads only from this site; the only outside request is the OpenStreetMap map tiles when you open the map. The source code is public, so anyone can check this.",ind_priv:"Privacy",
  off_1:"This page keeps a copy of itself and its latest data in this browser, so it opens even without internet.",off_map:"The offline map works with no internet connection. Download it now and keep it on your device.",off_tg:"If this site cannot be reached, the same updates are published on Telegram.",
  updated:"Data compiled",ago:"ago",min:"min",h:"h",d:"d",now:"just now",
  prep_h:"Preparedness steps",newdata:"New data · Refresh",offline:"Offline (saved data)",
  share:"Share link",copied:"Link copied",find_place:"Search reports by city or area",side_hide:"Hide sidebar",side_show:"Show sidebar",
  th_aria:"Appearance",th_auto:"Auto",th_light:"Light",th_dark:"Dark",info_l:"Details: {h}",close:"Close",data_h:"About this data",
  live_d:"The data was compiled in the last two hours.",stale_d:"The latest data is more than two hours old.",off_d:"The live sources did not answer in the last run; this is the last saved data.",
  
  
  n_evac:"Evacuation notices, last 24 h: {n}",n_air:"Airspace notices, last 24 h: {n}",n_none:"No evacuation or airspace notices in the last 24 h",
  sig_none:"All {t} signals are at their normal level.",sig_watch:"Above normal: {l} ({n} of {t} signals).",
  sig_alert:"Above normal: {l} ({n} of {t} signals, {a} high).",
  facts_h:"Last 24 hours",f_evac:"Evacuation notices",f_air:"Airspace notices",f_rep:"Reports",f_alert:"High",f_watch:"Elevated",
  s_odds_us:"Market odds, US–Iran, 7 days",s_odds_il:"Market odds, Israel–Iran, 7 days",s_kinetic:"Kinetic reports, 24 h",s_evac:"Evacuation notices, 24 h",s_airspace:"Airspace notices, 24 h",s_tone:"Escalatory headlines, 24 h",
  latest_h:"Latest reports",all_rep:"All reports ({n})",verified:"Verified",onmap:"Map",onmap_l:"Show on map: {p}",feed_none:"No reports match.",
  fc_h:"Estimated chance of a new round of strikes",fcw:{"24h":"within 24 hours","7d":"within 7 days","30d":"within 30 days"},
  fc_det:"Range, drivers and method",fc_est:"A statistical estimate from past patterns, not a certainty. Likely range: {r}.",
  fc_24h:"24 hours",fc_7d:"7 days",fc_30d:"30 days",fc_rng:"range {a}–{b}",fc_rng2:"{a}–{b}",fc_old:"estimated {a}",fc_lt1:"under 1%",fc_gt99:"over 99%",
  fc_l1:"A new round of strikes in the next 7 days looks unlikely, but it cannot be ruled out.",
  fc_l2:"A new round of strikes in the next 7 days is possible but not expected: about 1 in {n}.",
  fc_l3:"A new round of strikes in the next 7 days is quite possible: about 1 in {n}.",
  fc_l4:"A new round of strikes in the next 7 days is about as likely as not.",
  fc_l5:"A new round of strikes in the next 7 days is more likely than not.",
  fc_obs:"Under way",fc_obs_l:"Attacks are already being reported: this is observed, not predicted. The 7- and 30-day figures remain statistical estimates.",
  fc_act:"Strikes were reported in the past 7 days. These figures are for a new round after a quiet week.",
  fc_dr:"Driven by",fc_up:"raises it",fc_down:"lowers it",fc_acc:"How accurate is this?",fc_miss:"Not available today: {l}.",
  dr:{market:"market odds",market_change:"change in market odds",coverage:"news coverage volume",coverage_jump:"news coverage volume",coverage_z30:"news coverage volume",tone:"news tone",tone_change:"news tone",oil_change:"oil price"}},
 fa:{...T0.fa,brand:"سوسو",tagline:"پایش وضعیت ایران",irst:"تهران",skip:"رفتن به محتوا",
  tab_overview:"نمای کلی",tab_map:"نقشه",tab_reports:"گزارش‌ها",tab_news:"اخبار",tab_about:"درباره",tabs_aria:"بخش‌ها",lang_aria:"زبان",
  sig_h:"نشانه‌های هشدار زودهنگام",method_h:"روش‌شناسی و منابع",l_tg:"کانال تلگرام",more_l:"گزینه‌های بیشتر",side_l:"نوار کناری",side_fc:"احتمال دور تازه حملات",side_fc_l:"پیش‌بینی تشدید درگیری",side_go:"دسترسی سریع",side_off:"استفاده آفلاین",side_meth:"منابع و روش",side_share:"اشتراک و دنبال کردن",side_set:"ظاهر و زبان",
  safe_h:"ایمن بمانید",safe_now:"الان چه کنیم",safe_near:"مکان‌های امن نزدیک من",safe_priv:"موقعیت شما فقط روی همین دستگاه برای اندازه‌گیری فاصله استفاده می‌شود و هرگز به جایی فرستاده نمی‌شود.",
  sp_chip:"مکان‌های امن",sp_t:{h:"بیمارستان",c:"درمانگاه",f:"داروخانه",m:"مترو",o:"فضای باز (پارک)"},sp_unnamed:"بدون نام روی نقشه",sp_zoom:"برای دیدن مکان‌های امن، نقشه را بزرگ کنید.",
  sp_find:"در حال یافتن موقعیت شما روی همین دستگاه…",sp_noloc:"موقعیت شما در دسترس نیست. اجازه موقعیت را برای این صفحه بدهید، یا «مکان‌های امن» را روی نقشه روشن کنید.",sp_fail:"مکان‌های امن بارگیری نشد. پس از یک بار بارگیری در حالت آنلاین، برای استفاده آفلاین نگه داشته می‌شوند.",sp_out:"برای این موقعیت داده‌ای از مکان‌های امن نیست.",
  sp_m:"{n} متر",sp_km:"{n} کیلومتر",sp_note:"از اوپن‌استریت‌مپ (ODbL) که ممکن است کامل نباشد. مترو و زیرزمین هنگام انفجار پناه می‌دهند؛ پارک‌ها فضای باز پس از زلزله‌اند.",
  ind_s:"مستقل، بدون ردیاب، بدون جمع‌آوری اطلاعات شخصی",ind_h:"مستقل",ind:"سوسو مستقل است و به هیچ کشور، دولت، حزب یا گروهی وابسته نیست. ابزار جاسوسی نیست، هیچ اطلاعات شخصی از شما جمع نمی‌کند و فقط برای ایمنی مردم ساخته شده است.",ind_more:"این صفحه حساب کاربری، کوکی، ابزار آمار یا ردیاب ندارد. فقط از همین سایت بارگیری می‌شود؛ تنها درخواست بیرونی، کاشی‌های نقشه اوپن‌استریت‌مپ هنگام باز کردن نقشه است. کد منبع عمومی است و هر کسی می‌تواند این را بررسی کند.",ind_priv:"حریم خصوصی",
  off_1:"این صفحه نسخه‌ای از خود و تازه‌ترین داده‌هایش را در همین مرورگر نگه می‌دارد تا بدون اینترنت هم باز شود.",off_map:"نقشه آفلاین بدون اینترنت کار می‌کند. همین حالا آن را دانلود کنید و روی دستگاه خود نگه دارید.",off_tg:"اگر این سایت در دسترس نبود، همین به‌روزرسانی‌ها در تلگرام هم منتشر می‌شود.",
  updated:"به‌روزرسانی داده",ago:"پیش",min:"دقیقه",h:"ساعت",d:"روز",now:"لحظاتی پیش",
  prep_h:"گام‌های آمادگی",newdata:"بارگذاری داده تازه",offline:"آفلاین (داده ذخیره‌شده)",
  share:"اشتراک‌گذاری پیوند",copied:"پیوند کپی شد",find_place:"جستجوی گزارش‌ها بر اساس شهر یا منطقه",side_hide:"پنهان کردن نوار کناری",side_show:"نمایش نوار کناری",
  th_aria:"ظاهر",th_auto:"خودکار",th_light:"روشن",th_dark:"تیره",info_l:"جزئیات: {h}",close:"بستن",data_h:"درباره این داده‌ها",
  live_d:"داده‌ها در دو ساعت گذشته گردآوری شده‌اند.",stale_d:"تازه‌ترین داده بیش از دو ساعت پیش گردآوری شده است.",off_d:"منابع زنده در آخرین اجرا پاسخ ندادند؛ این آخرین داده ذخیره‌شده است.",
  
  
  n_evac:"هشدار تخلیه در ۲۴ ساعت گذشته: {n}",n_air:"اطلاعیه حریم هوایی در ۲۴ ساعت گذشته: {n}",n_none:"در ۲۴ ساعت گذشته هشدار تخلیه یا اطلاعیه حریم هوایی نبوده است",
  sig_none:"هر {t} نشانه در سطح عادی‌اند.",sig_watch:"بالاتر از سطح عادی: {l} ({n} از {t} نشانه).",
  sig_alert:"بالاتر از سطح عادی: {l} ({n} از {t} نشانه، {a} مورد در سطح بالا).",
  facts_h:"۲۴ ساعت گذشته",f_evac:"هشدار تخلیه",f_air:"اطلاعیه حریم هوایی",f_rep:"گزارش",f_alert:"بالا",f_watch:"افزایش‌یافته",
  s_odds_us:"برآورد بازار، آمریکا–ایران، ۷ روز",s_odds_il:"برآورد بازار، اسرائیل–ایران، ۷ روز",s_kinetic:"گزارش‌های درگیری، ۲۴ ساعت",s_evac:"هشدارهای تخلیه، ۲۴ ساعت",s_airspace:"اطلاعیه‌های حریم هوایی، ۲۴ ساعت",s_tone:"سرخط‌های تنش‌زا، ۲۴ ساعت",
  latest_h:"آخرین گزارش‌ها",all_rep:"همه گزارش‌ها ({n})",verified:"تأییدشده",onmap:"نقشه",onmap_l:"نمایش روی نقشه: {p}",feed_none:"گزارشی یافت نشد.",
  fc_h:"برآورد احتمال آغاز دور تازه‌ای از حملات",fcw:{"24h":"تا ۲۴ ساعت","7d":"تا ۷ روز","30d":"تا ۳۰ روز"},
  fc_det:"بازه، عوامل و روش",fc_est:"برآوردی آماری بر پایه الگوهای گذشته است، نه قطعی. بازه محتمل: {r}.",
  fc_24h:"۲۴ ساعت",fc_7d:"۷ روز",fc_30d:"۳۰ روز",fc_rng:"بازه {a} تا {b}",fc_rng2:"{a} تا {b}",fc_old:"برآورد {a}",fc_lt1:"کمتر از ۱٪",fc_gt99:"بیش از ۹۹٪",
  fc_l1:"آغاز دور تازه‌ای از حملات در ۷ روز آینده بعید به نظر می‌رسد، اما منتفی نیست.",
  fc_l2:"آغاز دور تازه‌ای از حملات در ۷ روز آینده ممکن است، اما انتظار نمی‌رود: حدود ۱ از {n}.",
  fc_l3:"آغاز دور تازه‌ای از حملات در ۷ روز آینده کاملاً ممکن است: حدود ۱ از {n}.",
  fc_l4:"آغاز دور تازه‌ای از حملات در ۷ روز آینده تقریباً به همان اندازه محتمل است که نامحتمل.",
  fc_l5:"آغاز دور تازه‌ای از حملات در ۷ روز آینده محتمل‌تر از رخ ندادن آن است.",
  fc_obs:"در جریان",fc_obs_l:"حمله‌ها هم‌اکنون گزارش می‌شوند: این مشاهده است، نه پیش‌بینی. ارقام ۷ و ۳۰ روزه همچنان برآورد آماری‌اند.",
  fc_act:"در ۷ روز گذشته حملاتی گزارش شده است. این ارقام برای آغاز دور تازه پس از یک هفته آرام است.",
  fc_dr:"عوامل اصلی",fc_up:"افزایش‌دهنده",fc_down:"کاهش‌دهنده",fc_acc:"این پیش‌بینی چقدر دقیق است؟",fc_miss:"امروز در دسترس نبود: {l}.",
  dr:{market:"احتمال بازار پیش‌بینی",market_change:"تغییر احتمال بازار",coverage:"حجم پوشش خبری",coverage_jump:"حجم پوشش خبری",coverage_z30:"حجم پوشش خبری",tone:"لحن اخبار",tone_change:"لحن اخبار",oil_change:"قیمت نفت"}}
};
const root=document.documentElement;
let LANG=root.lang==="fa"?"fa":"en";
const $=id=>document.getElementById(id);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const t=(k,v={})=>(T[LANG][k]??k).replace(/\{(\w+)\}/g,(_,x)=>v[x]??"");
const NF={en:new Intl.NumberFormat("en-US"),fa:new Intl.NumberFormat("fa-IR")};
const num=n=>NF[LANG].format(n);
const DTF={};
const dtf=(loc,opt)=>{const k=loc+JSON.stringify(opt);return DTF[k]||(DTF[k]=new Intl.DateTimeFormat(loc,opt));};
const loc=()=>LANG==="fa"?"fa-IR-u-ca-persian":"en-GB";
const fmtTime=(iso,opt)=>iso?dtf(loc(),{timeZone:"Asia/Tehran",...opt}).format(new Date(iso)):"";
function ago(iso){const m=Math.round((Date.now()-new Date(iso))/60000);if(isNaN(m))return "";
  if(m<1)return t("now");if(m<60)return num(m)+" "+t("min")+" "+t("ago");const h=Math.round(m/60);
  if(h<48)return num(h)+" "+t("h")+" "+t("ago");return num(Math.round(h/24))+" "+t("d")+" "+t("ago");}
const LVC={Low:"var(--green)",Elevated:"var(--amber)",High:"var(--red)",Severe:"var(--red)",Attacks:"var(--red)"};
const PAIR_FA={"US–Iran":"آمریکا–ایران","Israel–Iran":"اسرائیل–ایران"};
const pairName=p=>LANG==="fa"?(PAIR_FA[p]||p):p;
const PLACE_FA={tehran:"تهران",alborz:"البرز",karaj:"کرج",isfahan:"اصفهان",esfahan:"اصفهان",fars:"فارس",shiraz:"شیراز",khuzestan:"خوزستان",ahvaz:"اهواز",ahwaz:"اهواز",
 hormozgan:"هرمزگان","bandar abbas":"بندرعباس",jask:"جاسک",qeshm:"قشم",kish:"کیش",larak:"لارک",hormuz:"هرمز",minab:"میناب",sirik:"سیریک",bushehr:"بوشهر",asaluyeh:"عسلویه",kangan:"کنگان",
 kerman:"کرمان",sistan:"سیستان",baluchestan:"بلوچستان",zahedan:"زاهدان",chabahar:"چابهار",konarak:"کنارک",yazd:"یزد",semnan:"سمنان",qom:"قم",markazi:"مرکزی",arak:"اراک",
 hamadan:"همدان",kermanshah:"کرمانشاه",kurdistan:"کردستان",sanandaj:"سنندج",ilam:"ایلام",lorestan:"لرستان",khorramabad:"خرم‌آباد",borujerd:"بروجرد",
 "east azerbaijan":"آذربایجان شرقی","west azerbaijan":"آذربایجان غربی",azerbaijan:"آذربایجان",tabriz:"تبریز",urmia:"ارومیه",ardabil:"اردبیل",zanjan:"زنجان",qazvin:"قزوین",
 gilan:"گیلان",rasht:"رشت",mazandaran:"مازندران",sari:"ساری",golestan:"گلستان",gorgan:"گرگان",khorasan:"خراسان",mashhad:"مشهد",birjand:"بیرجند",bojnurd:"بجنورد",
 "chaharmahal":"چهارمحال",bakhtiari:"بختیاری",shahrekord:"شهرکرد",kohgiluyeh:"کهگیلویه",yasuj:"یاسوج",dezful:"دزفول",abadan:"آبادان",khorramshahr:"خرمشهر",
 mahshahr:"ماهشهر",omidiyeh:"امیدیه",ramshir:"رامشیر",sardasht:"سردشت",natanz:"نطنز",fordow:"فردو",parchin:"پارچین",piranshahr:"پیرانشهر",mahabad:"مهاباد",
 khasab:"خصب",ramhormoz:"رامهرمز",kuhestak:"کوهستک",bandar:"بندر",lavan:"لاوان",hengam:"هنگام",siri:"سیری",genaveh:"گناوه",deylam:"دیلم",behbahan:"بهبهان",shush:"شوش",andimeshk:"اندیمشک",susangerd:"سوسنگرد",izeh:"ایذه",masjed:"مسجد",bastak:"بستک",lengeh:"لنگه",parsian:"پارسیان",jiroft:"جیرفت",bam:"بم",iranshahr:"ایرانشهر",saravan:"سراوان",kashan:"کاشان",shahinshahr:"شاهین‌شهر",oman:"عمان","persian gulf":"خلیج فارس","strait of hormuz":"تنگه هرمز"};
/* "Jask, Hormozgan" reads "جاسک، هرمزگان" in Persian when every part is a known name; otherwise as given */
const placeName=(p,pf)=>{if(LANG!=="fa"||!p)return p||"";if(pf)return pf;const parts=p.split(/,\s*/).map(x=>PLACE_FA[x.toLowerCase()]);
  return parts.every(Boolean)?parts.join("، "):p;};
/* Report types arrive in title case ("Field Report"); the page uses sentence case */
const typeName=a=>LANG==="fa"&&a.type_fa?a.type_fa:(a.type||"").split(" ").map((w,i)=>i&&!/^[A-Z]{2,}$/.test(w)?w.toLowerCase():w).join(" ");
/* A middle dot reads as the Persian zero (۰), so Persian text separates with a comma */
const SEP=()=>LANG==="fa"?"، ":" · ";
const PIN='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/></svg>';
function texts(scope){const r=scope||document;r.querySelectorAll("[data-i]").forEach(e=>e.textContent=t(e.dataset.i));
  r.querySelectorAll("[data-ia]").forEach(e=>e.setAttribute("aria-label",t(e.dataset.ia)));
  r.querySelectorAll("[data-ih]").forEach(e=>e.setAttribute("aria-label",t("info_l",{h:t(e.dataset.ih)})));}
const HM={hour:"2-digit",minute:"2-digit",hour12:false};
const clockAt=(tz,n)=>dtf(LANG==="fa"?"fa-IR":"en-GB",{timeZone:tz,...HM}).format(n);
const dateNow=n=>LANG==="fa"
    ?dtf("fa-IR-u-ca-persian",{timeZone:"Asia/Tehran",weekday:"long",day:"numeric",month:"long"}).format(n).replace(/,/g,"،")
    :dtf("en-GB",{timeZone:"Asia/Tehran",weekday:"short",day:"numeric",month:"short"}).format(n);
function clocks(){$("ct").textContent=$("ct2").textContent=clockAt("Asia/Tehran",new Date());}
/* The pill says how fresh the data is at a glance: Live, Delayed or No live feed, and how long ago it was compiled.
   Without a connection the page (from the saved copy) says so */
function status(){
  const mins=(Date.now()-new Date(S.generated))/60000,st=!S.live?"off":mins>(S.atk?30:120)?"stale":"live",net=navigator.onLine===false;
  $("pill").className="pill "+(net&&st==="live"?"stale":st);$("pillt").textContent=(net?t("offline"):t(st))+SEP()+ago(S.generated);S.st=st;sideStatus();
}
function renderStatus(){
  const lv=S.level;$("status").style.setProperty("--lv",LVC[lv]||"var(--label-3)");
  $("lvl").textContent=lv?(T[LANG].lv[lv]||lv):"–";
  $("mean").textContent=lv==="Attacks"?atkMean(T[LANG],LANG==="fa"):lv?(T[LANG].mean[lv]||""):"";
  /* Above Low, what to do comes right under the level: the preparedness steps move up from the end of the card */
  const act=!!lv&&lv!=="Low";$("prepgo").hidden=!act;$("prepm").hidden=act;
  /* Attacks reported now: the link under the level goes to Stay safe, which moves to the top of the overview */
  if(S.atk)root.dataset.atk="";else delete root.dataset.atk;$("prepgo").href=S.atk?"#safe":"#prepare";$("prepgo").querySelector("span").dataset.i=S.atk?"safe_now":"prep_h";$("prepgo").querySelector("span").textContent=t(S.atk?"safe_now":"prep_h");
  const SG=(S.signals||[]).filter(g=>!g.info),RK={ok:0,watch:1,alert:2};
  const hot=SG.filter(g=>g.state!=="ok").sort((a,b)=>RK[b.state]-RK[a.state]),al=hot.filter(g=>g.state==="alert").length;
  const lab=g=>{const x=t("s_"+g.id).split(/[,،]/)[0];return (LANG==="en"?x.charAt(0).toLowerCase()+x.slice(1):x)+(g.id.startsWith("odds")?" ("+pairName(g.pair)+")":"");};
  const lst=hot.map(lab).join(LANG==="fa"?"، ":", ");
  $("sigsum").textContent=!SG.length?"":!hot.length?t("sig_none",{t:num(SG.length)}):t(al?"sig_alert":"sig_watch",{n:num(hot.length),t:num(SG.length),a:num(al),l:lst});
  const I=S.ind||{},ev=I.evac24||0,nt=I.notam24||0,n=[];
  /* A count above normal says so in words as well as colour (High / Elevated, as the signals card) */
  const fact=(cls,k,v)=>`<div class="fact ${cls}"><dt><i aria-hidden="true"></i>${t(k)}</dt><dd>${cls?`<small class="fst">${t("f_"+cls)}</small>`:""}${num(v)}</dd></div>`;
  $("facts").innerHTML=S.ind?`<h2 id="facts-h">${t("facts_h")}</h2><dl>`+fact(ev?"alert":"","f_evac",ev)+fact(nt>=3?"alert":nt?"watch":"","f_air",nt)+fact("","f_rep",S.count_alerts||0)+"</dl>":"";
  $("facts").hidden=!S.ind;
  if(ev)n.push(`<a class="ntc alert" href="#reports"><i></i>${esc(t("n_evac",{n:num(ev)}))}</a>`);
  if(nt)n.push(`<a class="ntc ${nt>=3?"alert":"watch"}" href="#reports"><i></i>${esc(t("n_air",{n:num(nt)}))}</a>`);
  $("notices").innerHTML=n.join("");
  renderForecast();
  status();
}
/* Escalation forecast (src/forecast.py): a statistical estimate, shown with its range and main inputs */
/* every probability shown is an estimate: 1–99 %, else "over 99%" / "under 1%" (never 0 or 100) */
const fcp=p=>p==null||isNaN(p)?"–":p>=0.995?t("fc_gt99"):p<0.005?t("fc_lt1"):(LANG==="fa"?num(Math.round(p*100))+"٪":Math.round(p*100)+"%");
function renderForecast(){const F=S.fc,el=$("forecast");el.hidden=!F||!F.h;if(el.hidden)return;
  const H=F.h,w=(H["7d"]||{}).p,DR=T[LANG].dr,L=LANG==="fa"?"، ":", ";
  const line=w==null?"":w<0.05?t("fc_l1"):w<0.15?t("fc_l2",{n:num(Math.max(2,Math.round(1/w)))}):w<0.35?t("fc_l3",{n:num(Math.max(2,Math.round(1/w)))}):w<0.65?t("fc_l4"):t("fc_l5");
  const K=["24h","7d","30d"],A=S.atk,cell=k=>`<div><dt>${T[LANG].fcw[k]}</dt><dd><span class="p">${A&&k==="24h"?t("fc_obs"):fcp((H[k]||{}).p)}</span></dd></div>`;
  const rg=K.filter(k=>H[k]&&H[k].low!=null&&H[k].high!=null).map(k=>`${T[LANG].fcw[k]}: ${t("fc_rng2",{a:fcp(H[k].low),b:fcp(H[k].high)})}`).join(LANG==="fa"?"؛ ":"; ");
  const seen={},dr=(F.dr||[]).filter(d=>DR[d.id]&&!seen[DR[d.id]]&&(seen[DR[d.id]]=1));
  const miss=(F.missing||[]).map(k=>DR[k]).filter(Boolean),old=F.t&&Date.now()-new Date(F.t)>3*3600e3;
  el.innerHTML=`<h2 id="fc-h">${t("fc_h")}</h2><dl class="fcn" aria-labelledby="fc-h">${K.map(cell).join("")}</dl>`+
    `<p class="line">${esc(A?t("fc_obs_l"):F.state==="active"?t("fc_act")+" "+line:line)}</p>`+
    `<details class="fcd"><summary>${t("fc_det")}</summary><div class="body">`+
    (dr.length?`<p class="drv">${t("fc_dr")}: ${dr.map(d=>`<b>${esc(DR[d.id])} ${d.dir==="up"?"↑":"↓"}</b><span class="vh"> ${t(d.dir==="up"?"fc_up":"fc_down")}</span>`).join(L)}</p>`:"")+
    `<p>${esc(t("fc_est",{r:rg}))}</p>`+
    (old||miss.length?`<p>${old?esc(t("fc_old",{a:ago(F.t)}))+(miss.length?SEP():""):""}${miss.length?esc(t("fc_miss",{l:miss.join(L)})):""}</p>`:"")+
    `<p><a href="#accuracy">${t("fc_acc")}</a></p></div></details>`;}
function item(a){const p=LANG==="fa"&&a.fa?a.fa:a.en,ty=typeName(a),pl=placeName(a.place,a.place_fa),has=a.lat!=null;
  return `<li class="rep"${has?` data-k="${a.k}"`:""}><div class="r1"><span class="tp-l"><i style="background:${esc(a.color)}"></i>${esc(ty)}</span>${a.verified?`<span class="ver">${t("verified")}</span>`:""}<time datetime="${esc(a.t)}" title="${esc(ago(a.t))}"><bdi>${fmtTime(a.t,Date.now()-new Date(a.t)>864e5?{day:"numeric",month:"short",...HM}:HM)}</bdi></time></div>`+
   `<div class="place"><bdi>${esc(pl)}</bdi></div>`+(p?`<div class="desc" dir="${LANG==="fa"&&a.fa?"rtl":"auto"}"${LANG==="fa"&&!a.fa?' lang="en"':""}>${esc(p)}</div>`:"")+
   (has?`<button class="onmap" data-k="${a.k}" aria-label="${esc(t("onmap_l",{p:pl||ty}))}" title="${esc(t("onmap_l",{p:pl||ty}))}">${PIN}</button>`:"")+`</li>`;}
function renderLatest(){const top=S.top||[];
  $("latest").innerHTML=top.length?top.map(item).join(""):`<li class="empty">${t("feed_none")}</li>`;
  $("allrep").textContent=t("all_rep",{n:num(S.count_alerts)});}
/* The selected section: tab bar and sidebar. The pill that marks it is placed and moved by motion.js (until then the chosen tab carries the pill colour) */
function tabsSel(){const cur=root.dataset.tab;document.querySelectorAll("[role=tab]").forEach(a=>{const on=a.dataset.tab===cur;a.setAttribute("aria-selected",on);a.tabIndex=on?0:-1;});
  document.querySelectorAll(".si[data-go]").forEach(a=>{if(a.dataset.go===cur)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});pills();}
function pills(){if(typeof MO=="object")MO.up();}
/* Header: always one line. When it does not fit, the Tehran time goes first, then appearance and language move into
   the "more" menu, then the section names give way to their icons (names stay as labels and tooltips), then the brand name */
const HD=["","nc","m","nc m","nc m ic","nc m ic nb"];
function fitBar(){const b=$("bar"),tr=$("tabrow"),tb=$("tabs"),inHead=getComputedStyle(tr).position==="relative";
  /* Fits when every item in the bar's flow stays inside its padding (so nothing comes closer than --bar-p to the glass rim) */
  const fits=()=>{const r=b.getBoundingClientRect(),c=getComputedStyle(b),L=r.left+parseFloat(c.paddingLeft)-1,R=r.right-parseFloat(c.paddingRight)+1;
    return [...b.children].every(e=>{const q=e.getBoundingClientRect(),p=getComputedStyle(e).position;return !q.width||p==="fixed"||p==="absolute"||q.left>=L&&q.right<=R;});};
  for(const h of HD){if(h)root.dataset.hd=h;else delete root.dataset.hd;
    if(fits()&&(!inHead||tb.offsetWidth<=tr.clientWidth+1))break;}
  const ic=/ic/.test(root.dataset.hd||"");document.querySelectorAll(".tab").forEach(a=>{if(ic)a.title=a.textContent;else a.removeAttribute("title");});pills();}
/* Sidebar summary: the ground activity level with its freshness, and the forecast's three numbers */
function sideStatus(){const lv=S.level,F=S.fc,H=F&&F.h,p=$("pill");
  $("sstl").textContent=lv?(T[LANG].lv[lv]||lv):"–";$("sstl").style.color=LVC[lv]||"";
  $("sstp").className="sst-f "+p.className.replace("pill","").trim();$("sstf").textContent=$("pillt").textContent;
  $("sfc").hidden=!H;if(H)$("sfn").innerHTML=["24h","7d","30d"].map(k=>`<span><b>${S.atk&&k==="24h"?t("fc_obs"):fcp((H[k]||{}).p)}</b><small>${t("fc_"+k)}</small></span>`).join("");}
function boot(){texts();$("tabs").setAttribute("aria-label",t("tabs_aria"));tabsSel();clocks();renderStatus();renderLatest();fitBar();}
boot();
