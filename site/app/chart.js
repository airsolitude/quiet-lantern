/* Odds history chart: uPlot (self-hosted), data from data/odds_history.json, loaded when the chart nears the screen */
const HC={data:null,h:localStorage.getItem("utm_hz")||"week",range:0,off:{},u:null,io:null,loaded:false};
/* Data Saver: the chart (uPlot and its history, about 60 KB) waits for a tap */
function watchHist(){if(HC.loaded||HC.io)return;
  /* The button sits beside the chart, not inside it: everything in a role=img element is hidden from screen readers */
  if(navigator.connection&&navigator.connection.saveData){const el=$("hchart"),w=document.createElement("div");el.hidden=true;
    w.className="hchart hcs";w.innerHTML=`<div class="msg"><button class="more" data-chart data-i="chart_show">${t("chart_show")}</button></div>`;el.after(w);
    w.querySelector("button").onclick=()=>{w.remove();el.hidden=false;el.innerHTML=`<div class="msg">${t("loading")}</div>`;el.focus({preventScroll:true});loadHist();};HC.io=1;return;}
  if(!("IntersectionObserver" in window))return loadHist();
  HC.io=new IntersectionObserver(es=>{if(es.some(x=>x.isIntersecting)){HC.io.disconnect();loadHist();}},{rootMargin:"200px"});HC.io.observe($("histp"));}
function loadHist(){
  if(HC.loaded)return;HC.loaded=true;
  const css=document.createElement("link");css.rel="stylesheet";css.href="vendor/uplot.css";document.head.appendChild(css);
  const s=document.createElement("script");s.src="vendor/uplot.js";s.async=true;
  const data=fetch("data/odds_history.json",{cache:"no-cache"}).then(r=>r.ok?r.json():null).catch(()=>null);
  s.onload=()=>data.then(d=>{if(!d||!d.days){$("hchart").innerHTML=`<div class="msg">${t("hist_none")}</div>`;return;}HC.data=d;drawHist();});
  s.onerror=()=>{$("hchart").innerHTML=`<div class="msg">${t("hist_none")}</div>`;};
  document.head.appendChild(s);
}
const hx=d=>Date.parse(d.length===10?d+"T12:00:00Z":d)/1000;
/* Series colours (--chart-1 blue, --chart-2 plum) are told apart by every colour vision type and also by line: solid, dashed */
const HPAIRS=[["US–Iran","--chart-1"],["Israel–Iran","--chart-2"]];
function hfmt(ts,opt){return dtf(loc(),{timeZone:"Asia/Tehran",...opt}).format(new Date(ts*1000));}
const hpc=v=>fcp(v==null?null:v/100),hax=v=>num(v)+(LANG==="fa"?"٪":"%");
function drawHist(){
  const d=HC.data,el=$("hchart");if(!d||!window.uPlot||!el.clientWidth)return;
  if(HC.u){HC.u.destroy();HC.u=null;}
  el.innerHTML="";
  const xs=d.days.map(hx),cols=HPAIRS.map(([,v])=>cssv(v)),grid=cssv("--separator"),muted=cssv("--label-2"),text=cssv("--label");
  const ys=HPAIRS.map(([p])=>(d.series[p]||{})[HC.h]||xs.map(()=>null));
  const font=`13px ${cssv("--sans")||"system-ui"}`;
  const axis={stroke:muted,font,grid:{stroke:grid,width:1},ticks:{stroke:grid,width:1,size:4}};
  const opts={
    width:el.clientWidth,height:el.clientHeight,
    padding:[14,10,0,0],
    cursor:{drag:{x:true,y:false,setScale:true},points:{size:7,width:2},focus:{prox:30}},
    legend:{show:false},
    focus:{alpha:.35},
    scales:{x:{time:true},y:{range:[0,100]}},
    series:[{},...HPAIRS.map(([p],i)=>({label:p,stroke:cols[i],width:2.5,dash:i?[7,5]:undefined,spanGaps:false,show:!HC.off[p],points:{show:false}}))],
    axes:[
      {...axis,space:84,values:(u,v)=>v.map(ts=>{const span=u.scales.x.max-u.scales.x.min;
        return span>200*86400?hfmt(ts,{month:"short",year:"2-digit"}):hfmt(ts,{day:"numeric",month:"short"});})},
      {...axis,size:44,splits:()=>[0,25,50,75,100],values:(u,v)=>v.map(hax)}
    ],
    hooks:{
      setCursor:[u=>hleg(u)],
      setScale:[(u,k)=>{if(k==="x")$("hreset").hidden=!HC.zoomed;}],
      setSelect:[u=>{if(u.select.width>0)HC.zoomed=true;}],
      draw:[u=>{const c=u.ctx;c.save();c.font=font;c.fillStyle=muted;c.strokeStyle=muted;c.setLineDash([3,4]);c.lineWidth=1;
        const pr=devicePixelRatio||1,lf=`${11*pr}px ${cssv("--sans")||"system-ui"}`;
        (d.events||[]).forEach((e,k)=>{const x=Math.round(u.valToPos(hx(e.date),"x",true));
          if(x<u.bbox.left||x>u.bbox.left+u.bbox.width)return;
          c.beginPath();c.moveTo(x+.5,u.bbox.top);c.lineTo(x+.5,u.bbox.top+u.bbox.height);c.stroke();
          if(u.bbox.width/pr<560)return;
          const lab=LANG==="fa"?e.fa:e.en;
          c.save();c.setLineDash([]);c.fillStyle=text;c.globalAlpha=.75;c.font=lf;c.direction=LANG==="fa"?"rtl":"ltr";
          c.textAlign="left";const w=c.measureText(lab).width,right=x+6*pr+w<=u.bbox.left+u.bbox.width;
          c.textAlign=right?"left":"right";c.direction="ltr";
          const ly=u.bbox.top+(14+k*18)*pr;c.globalAlpha=1;c.fillStyle=cssv("--bg-cell");
          c.fillRect(right?x+3*pr:x-w-9*pr,ly-12*pr,w+6*pr,16*pr);
          c.fillStyle=text;c.globalAlpha=.8;c.fillText(lab,right?x+6*pr:x-6*pr,ly);c.restore();});
        c.restore();}]
    }
  };
  HC.u=new uPlot(opts,[xs,...ys],el);
  /* Touch: horizontal drag moves the readout; vertical swipes still scroll the page */
  const ov=HC.u.over,tc=e=>{const r=ov.getBoundingClientRect(),x=e.touches[0].clientX-r.left;
    if(x>=0&&x<=r.width)HC.u.setCursor({left:x,top:r.height/2});};
  ov.addEventListener("touchstart",tc,{passive:true});ov.addEventListener("touchmove",tc,{passive:true});
  setRange(HC.range,true);
  hleg(HC.u);
  const li=d.days.length-1;
  delete el.dataset.ia;el.setAttribute("aria-label",t("hist_aria",{h:t(HC.h==="week"?"d7":"d30"),v:HPAIRS.map(([p],k)=>pairName(p)+" "+hpc(ys[k][li])).join(LANG==="fa"?"، ":", ")}));
  document.querySelectorAll("[data-hz]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.hz===HC.h));
}
function hleg(u){
  const d=HC.data;if(!d)return;
  let i=u.cursor.idx;if(i==null)i=d.days.length-1;
  const ts=u.data[0][i];
  const any=HPAIRS.some((_,k)=>u.data[k+1][i]!=null);
  $("hleg").innerHTML=`<span class="dt">${hfmt(ts,{day:"numeric",month:"short",year:"numeric"})}</span>`+
    HPAIRS.map(([p,v],k)=>`<button data-sp="${p}" class="${HC.off[p]?"off":""}" aria-pressed="${!HC.off[p]}"><i style="border-top-color:${cssv(v)};border-top-style:${k?"dashed":"solid"}" aria-hidden="true"></i>${pairName(p)} <b>${hpc(u.data[k+1][i])}</b></button>`).join("")+
    (any?"":`<span>${t("nodata")}</span>`)+
    (u.bbox&&u.bbox.width/(devicePixelRatio||1)>=560?[]:d.events||[]).filter(e=>Math.abs(hx(e.date)-ts)<=2.5*86400).map(e=>`<span>${esc(LANG==="fa"?e.fa:e.en)}</span>`).join("");
}
function setRange(days){
  HC.range=days;HC.zoomed=false;const u=HC.u;
  document.querySelectorAll("[data-r]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.r===days));
  if(!u)return;const xs=u.data[0],max=xs[xs.length-1];
  u.setScale("x",{min:days?max-days*86400:xs[0],max});
  $("hreset").hidden=true;
}
$("hchart").addEventListener("keydown",e=>{const u=HC.u;if(!u||!/^Arrow(Left|Right)$|^Home$|^End$/.test(e.key))return;e.preventDefault();
  const xs=u.data[0];let i=u.cursor.idx;if(i==null)i=xs.length-1;
  const lo=xs.findIndex(x=>x>=u.scales.x.min),hi=xs.length-1-[...xs].reverse().findIndex(x=>x<=u.scales.x.max);
  i=e.key==="Home"?lo:e.key==="End"?hi:Math.min(hi,Math.max(lo,i+(e.key==="ArrowRight"?1:-1)*(e.shiftKey?7:1)));
  u.setCursor({left:u.valToPos(xs[i],"x"),top:u.over.clientHeight/2});});
$("hz").onclick=e=>{const b=e.target.closest("[data-hz]");if(!b)return;HC.h=b.dataset.hz;localStorage.setItem("utm_hz",HC.h);drawHist();};
$("hr").onclick=e=>{const b=e.target.closest("[data-r]");if(b)setRange(+b.dataset.r);};
$("hreset").onclick=()=>setRange(HC.range);
$("hleg").onclick=e=>{const b=e.target.closest("[data-sp]");if(!b||!HC.u)return;const p=b.dataset.sp;HC.off[p]=!HC.off[p];
  HC.u.setSeries(HPAIRS.findIndex(x=>x[0]===p)+1,{show:!HC.off[p]});hleg(HC.u);};
if(window.ResizeObserver)new ResizeObserver(()=>{const el=$("hchart");if(HC.u&&el.clientWidth)HC.u.setSize({width:el.clientWidth,height:el.clientHeight});else if(HC.data&&!HC.u)drawHist();}).observe($("hchart"));

