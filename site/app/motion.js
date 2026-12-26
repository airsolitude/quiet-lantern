/* Motion, after iOS 26 Liquid Glass. The selection pills (header tabs and phone tab bar, sidebar rows, every segmented
   control) travel on a spring: response .5 s, damping .72 (about 4 % overshoot; settled in about .55 s). While travelling
   a pill stretches along its path (to about 22 %, leading edge ahead, a little thinner across) and squashes slightly on
   arrival (a livelier second spring, response .25 s, damping .42, follows the speed); in WebGL it turns into a clear glass
   lens (glassgl.js draws it, the pill fades to 28 %) until it settles. A tap mid-flight retargets from the current position
   and speed. Every button, tab and row presses in (scale .95, at most 6 px a side) and springs back with a slight overshoot
   (a CSS linear() spring, damping .5, .48 s); Enter and Space too. Reduce Motion: pills jump, presses only dim briefly.
   One rAF loop, running only while a pill moves */
const MO=(()=>{const root=document.documentElement,RM=matchMedia("(prefers-reduced-motion: reduce)"),W=4*Math.PI,K=W*W,C=1.44*W,K2=620,C2=20.9,P=new Map(),A=Math.abs;
  let raf=0,last=0,dir=root.dir;
  /* Where a pill goes in its host: [the element it marks, x, y, w, h]. A new element animates; the same one in a new layout jumps */
  function aim(el){const h=el.parentElement,c=el.classList;let s;
    if(c.contains("ssel")){s=h.querySelector(".si[aria-current]");s=s&&s.closest("li");return s&&s.offsetHeight?[s,0,s.offsetTop,el.offsetWidth,44]:0;}
    s=h.querySelector(c.contains("tsel")?".tab[aria-selected=true]":"button[aria-pressed=true]");
    return s&&s.offsetWidth?[s,s.offsetLeft,s.offsetTop,s.offsetWidth,s.offsetHeight]:0;}
  function put(p){const s=p.s,w=p.w,h=p.h,e=p.ax?[w*(1+s),h*(1-.45*s),p.d*s*w*.3,0]:[w*(1-.45*s),h*(1+s),0,p.d*s*h*.3],
      sx=e[0]/p.bw,sy=e[1]/p.bh,R=Math.min(p.R,e[0]/2,e[1]/2),t=p.el.style;
    t.transform=`translate(${p.x+(w-e[0])/2+e[2]}px,${p.y+(h-e[1])/2+e[3]}px) scale(${sx},${sy})`;
    t.borderRadius=A(sx-1)+A(sy-1)<1e-3?"":`${R/sx}px/${R/sy}px`;t.opacity=p.m>.01&&p.g&&root.classList.contains("lgw")?1-.72*p.m:"";}
  const rest=(p,x,y,w,h)=>Object.assign(p,{x,y,w,h,tx:x,ty:y,tw:w,th:h,vx:0,vy:0,vw:0,vh:0,s:0,vs:0,m:0,run:0});
  function up(){const snap=RM.matches||dir!==root.dir;dir=root.dir;
    document.querySelectorAll(".seg").forEach(s=>{if(!s.querySelector(":scope>.sp")){const i=document.createElement("i");i.className="sp";i.ariaHidden="true";s.prepend(i);}});
    document.querySelectorAll(".tsel,.ssel,.sp").forEach(el=>{let p=P.get(el);if(!p)P.set(el,p={el,d:1,ax:1,g:!!el.closest(".top,.side,.panel,details.box")&&!el.closest(".menu,dialog,#mapc")});
      const a=aim(el);if(!a){p.on=0;if(!el.hidden)el.hidden=true;return;}if(el.hidden)el.hidden=false;el.parentElement.classList.add("sx");
      const [on,x,y,w,h]=a,nw=p.on!==on;
      if(!nw&&p.tx===x&&p.ty===y&&p.tw===w&&p.th===h)return;
      p.bw=w;p.bh=h;if(!el.classList.contains("ssel")){el.style.width=w+"px";el.style.height=h+"px";}
      if(p.R0==null)p.R0=parseFloat(getComputedStyle(el).borderTopLeftRadius)||0;p.R=Math.min(p.R0,w/2,h/2);
      if(snap||!p.on||!nw&&!p.run){p.on=on;rest(p,x,y,w,h);put(p);return;}
      p.on=on;p.ax=A(x-p.x)>=A(y-p.y);Object.assign(p,{tx:x,ty:y,tw:w,th:h,run:1});if(!raf){last=0;raf=requestAnimationFrame(tick);}});
    P.forEach((p,el)=>{if(!el.isConnected)P.delete(el);});}
  function tick(t){raf=0;const dt=last?Math.min((t-last)/1e3,1/30):1/60,h=dt/4;last=t;let any=0,gl=0;
    P.forEach(p=>{if(!p.run)return;
      for(let i=0;i<4;i++){p.vx+=(K*(p.tx-p.x)-C*p.vx)*h;p.x+=p.vx*h;p.vy+=(K*(p.ty-p.y)-C*p.vy)*h;p.y+=p.vy*h;
        p.vw+=(K*(p.tw-p.w)-C*p.vw)*h;p.w+=p.vw*h;p.vh+=(K*(p.th-p.h)-C*p.vh)*h;p.h+=p.vh*h;
        const v=p.ax?p.vx:p.vy;if(A(v)>1)p.d=Math.sign(v);p.vs+=(K2*(Math.min(A(v)*1e-4,.22)-p.s)-C2*p.vs)*h;p.s+=p.vs*h;p.m+=(Math.min(A(v)/350,1)-p.m)*Math.min(1,h*16);}
      if(A(p.tx-p.x)+A(p.ty-p.y)+A(p.tw-p.w)+A(p.th-p.h)<.3&&A(p.vx)+A(p.vy)+A(p.vw)<6&&A(p.s)<.002&&A(p.vs)<.05&&p.m<.02)rest(p,p.tx,p.ty,p.tw,p.th);else any=1;
      put(p);gl|=p.g;});
    if(gl&&window.LGB)LGB(80);if(any)raf=requestAnimationFrame(tick);}
  new MutationObserver(up).observe(document.body,{subtree:true,attributes:true,attributeFilter:["aria-pressed","aria-selected","aria-current","hidden"]});
  /* Press: in on pointer down (or Enter/Space), back on release; glassgl.js reads the scale to brighten and magnify the glass */
  const PS="button,.tab,.si,.sst-a,.sfc",SPR=CSS.supports("transition-timing-function","linear(0,1)")?"linear("+Array.from({length:25},(_,i)=>{const t=i/50,d=14.46;
    return i>23?1:+(1-Math.exp(-8.35*t)*(Math.cos(d*t)+.577*Math.sin(d*t))).toFixed(4);})+")":"cubic-bezier(.3,1.3,.5,1)";
  let pe=null;
  function press(el,on){if(!el||!el.animate||el.disabled)return;const r=RM.matches,k=r?"opacity":"scale",f=parseFloat(getComputedStyle(el)[k]);
    if(el._pa)el._pa.cancel();el.classList.toggle("pr",on);
    el._pa=el.animate([{[k]:isNaN(f)?1:f},{[k]:on?(r?.7:Math.max(.95,1-6/(el.offsetWidth||1))):1}],on?{duration:r?80:170,easing:"cubic-bezier(.25,.8,.35,1)",fill:"forwards"}:{duration:r?120:480,easing:r?"ease-out":SPR});
    if(window.LGB)LGB(on?260:560);}
  const rel=()=>{if(pe){press(pe,false);pe=null;}},on=(e,f)=>addEventListener(e,f,{passive:true}),go=el=>{rel();pe=el;press(el,true);};
  on("pointerdown",e=>{if(!e.button)go(e.target.closest(PS));});on("pointerup",rel);on("pointercancel",rel);on("blur",rel);
  addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&!e.repeat&&e.target.closest)go(e.target.closest(PS));});
  addEventListener("keyup",e=>{if(e.key==="Enter"||e.key===" ")rel();});
  /* Hover (mouse): clear buttons lift 1 px (CSS); the glass follows */
  let hv=null;on("pointerover",e=>{const el=e.pointerType==="mouse"&&e.target.closest&&e.target.closest(".g");if(el!==hv){hv=el;if(window.LGB)LGB(360);}});
  up();return {up,P};})();
