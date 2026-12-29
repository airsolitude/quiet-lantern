/* First paint: as soon as the status card is parsed, the level word, what it means, its colour and the freshness word are
   filled from the status inlined in the page (no request), so the card never paints empty; boot.js then adds the rest.
   T0 holds these strings once; boot.js builds T on it */
const S=__STATUS__;
const T0={en:{lvl_k:"Ground activity level",live:"Live",stale:"Delayed",off:"No live feed",lv:{Low:"Low",Elevated:"Elevated",High:"High",Severe:"Severe"},mean:{Low:"Reported activity is near its usual level.",Elevated:"Reported activity is above its recent normal. Stay informed and review the preparedness steps.",
   High:"Reported activity is well above normal. Keep an emergency bag ready and follow official instructions.",Severe:"Reported activity is far above normal. Follow official emergency-management instructions now."}},fa:{lvl_k:"سطح فعالیت میدانی",live:"زنده",stale:"با تأخیر",off:"بدون داده زنده",lv:{Low:"پایین",Elevated:"افزایش‌یافته",High:"بالا",Severe:"بحرانی"},mean:{Low:"فعالیت گزارش‌شده نزدیک سطح معمول است.",Elevated:"فعالیت گزارش‌شده بالاتر از سطح عادی اخیر است. در جریان اخبار بمانید و گام‌های آمادگی را مرور کنید.",
   High:"فعالیت گزارش‌شده بسیار بالاتر از سطح عادی است. کیف اضطراری را آماده نگه دارید و از دستورهای رسمی پیروی کنید.",Severe:"فعالیت گزارش‌شده بسیار فراتر از سطح عادی است. همین حالا از دستورهای رسمی مدیریت بحران پیروی کنید."}}};
(function(){var d=document,g=function(i){return d.getElementById(i)},L=T0[d.documentElement.lang==="fa"?"fa":"en"],lv=S.level,
  m=(Date.now()-new Date(S.generated))/60000,st=!S.live?"off":m>120?"stale":"live";
  g("status").style.setProperty("--lv",{Low:"var(--green)",Elevated:"var(--amber)",High:"var(--red)",Severe:"var(--red)"}[lv]||"var(--label-3)");
  g("lvlk").textContent=L.lvl_k;g("lvl").textContent=lv?(L.lv[lv]||lv):"\u2013";g("mean").textContent=lv?(L.mean[lv]||""):"";
  g("pill").className="pill "+st;g("pillt").textContent=L[st];})();
