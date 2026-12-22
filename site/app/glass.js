/* Liquid Glass refraction, ported from iyinchao/liquid-glass-studio (MIT, © 2024 Charles Yin). The studio's shader
   bends the blurred backdrop at the rim of a rounded shape by Snell's law (edge factor -tan(θt-θi), θi from the depth
   into the rim, refraction index 1.4) and splits it slightly by colour (dispersion). Here that edge formula is drawn
   once per corner radius as nine small tiles (four corners, four edges), and each glass surface gets an SVG filter
   that places the tiles at its size and applies them to its backdrop after the blur. One set of tiles serves every
   surface with the same radius; nothing is computed per frame and nothing moves.
   Where: the header, tab bar and sidebar, the sheet and the map buttons; cards and boxes too on wide screens with a
   fine pointer (on phones cards keep the frosted glass, to spare a mid-range GPU while scrolling).
   Chromium only, with 4 GB of memory or more and no Data Saver: other engines keep the frosted glass, and
   Reduce Transparency or Increase Contrast turn the glass solid */
const LG=(()=>{
  const ua=navigator.userAgentData,cn=navigator.connection;
  const on=(ua&&ua.brands?ua.brands.some(b=>/Chromium/.test(b.brand)):/Chrome\//.test(navigator.userAgent))&&(navigator.deviceMemory||8)>=4&&!(cn&&cn.saveData);
  const off=matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more)"),wide=matchMedia("(min-width:761px) and (pointer:fine)");
  const els=new Set(),tiles={},made={};let defs=null,n=0,ro=null;
  const IOR=1.4,SPLIT=[1.14,1,0.86],SVGNS="http://www.w3.org/2000/svg";
  /* Rim thickness and the largest shift, after the studio's defaults (thickness 20): cards a little deeper than controls */
  const kind=el=>el.matches(".panel,details.box")?{th:22,max:14,card:true}:{th:14,max:8};
  /* Displacement of a point at signed distance d from the edge (negative inside), as the studio's refraction */
  function bend(di,th){if(di<=0||di>=th)return 0;const s=1-di/th,ti=Math.asin(s*s),tt=Math.asin(Math.sin(ti)/IOR);return -Math.tan(tt-ti);}
  /* Nine tiles for a radius: a square of side 2C+1 with that radius, cut into corners (C×C) and 1-pixel edge strips */
  function tileset(r,th){const key=r+"/"+th;if(tiles[key])return tiles[key];
    const C=Math.max(r,th)+1,W=2*C+1,c=document.createElement("canvas");c.width=c.height=W;
    const x=c.getContext("2d"),im=x.createImageData(W,W),p=im.data,h=W/2;
    for(let j=0;j<W;j++)for(let i=0;i<W;i++){const k=(j*W+i)*4,px=i+.5-h,py=j+.5-h,qx=Math.abs(px)-(h-r),qy=Math.abs(py)-(h-r);
      let d,nx,ny;if(qx>0&&qy>0){const l=Math.hypot(qx,qy);d=l-r;nx=qx/l;ny=qy/l;}else if(qx>qy){d=qx-r;nx=1;ny=0;}else{d=qy-r;nx=0;ny=1;}
      const f=bend(-d,th);p[k]=128-Math.sign(px)*nx*f*127;p[k+1]=128-Math.sign(py)*ny*f*127;p[k+2]=128;p[k+3]=255;}
    x.putImageData(im,0,0);
    const cut=(sx,sy,w,hh)=>{const o=document.createElement("canvas");o.width=w;o.height=hh;o.getContext("2d").drawImage(c,sx,sy,w,hh,0,0,w,hh);return o.toDataURL();};
    return tiles[key]={C,tl:cut(0,0,C,C),tr:cut(C+1,0,C,C),bl:cut(0,C+1,C,C),br:cut(C+1,C+1,C,C),t:cut(C,0,1,C),b:cut(C,C+1,1,C),l:cut(0,C,C,1),r:cut(C+1,C,C,1)};}
  function filter(w,h,r,k){const id0=w+"x"+h+"r"+r+"t"+k.th;if(made[id0])return made[id0];
    if(!defs){const s=document.createElementNS(SVGNS,"svg");s.setAttribute("aria-hidden","true");s.style.cssText="position:absolute;width:0;height:0";
      s.innerHTML="<defs></defs>";document.body.appendChild(s);defs=s.firstChild;}
    const T=tileset(r,k.th),C=T.C,mw=Math.max(0,w-2*C),mh=Math.max(0,h-2*C),id="lg"+(++n),S=2*Math.min(k.max,h/4);
    const img=(u,x,y,iw,ih,res)=>iw>0&&ih>0?`<feImage href="${u}" x="${x}" y="${y}" width="${iw}" height="${ih}" preserveAspectRatio="none" result="${res}"/>`:"";
    const parts=[[T.tl,0,0,C,C],[T.tr,w-C,0,C,C],[T.bl,0,h-C,C,C],[T.br,w-C,h-C,C,C],[T.t,C,0,mw,C],[T.b,C,h-C,mw,C],[T.l,0,C,C,mh],[T.r,w-C,C,C,mh]];
    const M=["1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0","0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0","0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0"];
    const f=document.createElementNS(SVGNS,"filter");
    [["id",id],["x",0],["y",0],["width",w],["height",h],["filterUnits","userSpaceOnUse"],["color-interpolation-filters","sRGB"]].forEach(([a,v])=>f.setAttribute(a,v));
    f.innerHTML=`<feFlood flood-color="rgb(128,128,128)" result="n"/>`+parts.map((q,i)=>img(...q,"t"+i)).join("")+
      `<feMerge result="m"><feMergeNode in="n"/>${parts.map((q,i)=>q[3]>0&&q[4]>0?`<feMergeNode in="t${i}"/>`:"").join("")}</feMerge>`+
      SPLIT.map((s,i)=>`<feDisplacementMap in="SourceGraphic" in2="m" scale="${(S*s).toFixed(2)}" xChannelSelector="R" yChannelSelector="G" result="d${i}"/><feColorMatrix in="d${i}" values="${M[i]}" result="c${i}"/>`).join("")+
      `<feComposite in="c0" in2="c1" operator="arithmetic" k2="1" k3="1" result="rg"/><feComposite in="rg" in2="c2" operator="arithmetic" k2="1" k3="1"/>`;
    defs.appendChild(f);return made[id0]=id;}
  function apply(el){if(!el.isConnected)return;el.style.backdropFilter="";
    const k=kind(el);if(k.card&&!wide.matches)return;
    const cs=getComputedStyle(el),b=cs.backdropFilter;if(off.matches||!b||b==="none")return;
    const w=Math.round(el.offsetWidth),h=Math.round(el.offsetHeight);if(w<16||h<16)return;
    const r=Math.round(Math.min(parseFloat(cs.borderTopLeftRadius)||0,w/2,h/2));
    el.style.backdropFilter=b+" url(#"+filter(w,h,r,k)+")";}
  function add(el){if(!on||!el||els.has(el))return;els.add(el);
    if(!ro)ro=new ResizeObserver(es=>es.forEach(e=>apply(e.target)));ro.observe(el);}
  const all=()=>els.forEach(apply);
  off.addEventListener?.("change",all);wide.addEventListener?.("change",all);
  return {add};
})();
document.querySelectorAll("[data-lg],.panel,details.box").forEach(LG.add);
