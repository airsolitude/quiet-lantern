/* Liquid Glass refraction, ported from iyinchao/liquid-glass-studio (MIT, © 2024 Charles Yin). The studio's shader
   bends the blurred backdrop at the rim of a rounded shape by Snell's law (edge factor -tan(θt-θi), θi from the depth
   into the rim, refraction index 1.4) and splits it slightly by colour. Here that edge formula draws a displacement
   map once per size, and an SVG filter applies it to the backdrop after the blur. Chromium only: other engines and
   small-memory devices keep the frosted base, and Reduce Transparency or Increase Contrast turn it off. Nothing moves */
const LG=(()=>{
  const ua=navigator.userAgentData,on=(ua&&ua.brands?ua.brands.some(b=>/Chromium/.test(b.brand)):/Chrome\//.test(navigator.userAgent))&&(navigator.deviceMemory||8)>2;
  const off=matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more)"),els=new Set(),made={};let defs=null,n=0,ro=null;
  const TH=14,IOR=1.4,SPLIT=[1.14,1,0.86];
  function dmap(w,h,r,D){const c=document.createElement("canvas");c.width=w;c.height=h;const x=c.getContext("2d"),im=x.createImageData(w,h),p=im.data;
    const hw=w/2,hh=h/2,th=Math.min(TH,hw,hh);
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){const k=(j*w+i)*4,px=i+.5-hw,py=j+.5-hh,qx=Math.abs(px)-(hw-r),qy=Math.abs(py)-(hh-r);
      let d,nx,ny;if(qx>0&&qy>0){const l=Math.hypot(qx,qy);d=l-r;nx=qx/l;ny=qy/l;}else if(qx>qy){d=qx-r;nx=1;ny=0;}else{d=qy-r;nx=0;ny=1;}
      let dx=0,dy=0;const di=-d;
      if(di>0&&di<th){const s=1-di/th,ti=Math.asin(s*s),tt=Math.asin(Math.sin(ti)/IOR),f=-Math.tan(tt-ti);
        dx=-Math.sign(px)*nx*f;dy=-Math.sign(py)*ny*f;}
      p[k]=128+dx*127;p[k+1]=128+dy*127;p[k+2]=128;p[k+3]=255;}
    x.putImageData(im,0,0);return c.toDataURL();}
  function filter(w,h,r){const key=w+"x"+h+"r"+r;if(made[key])return made[key];
    if(!defs){const s=document.createElementNS("http://www.w3.org/2000/svg","svg");s.setAttribute("aria-hidden","true");s.style.cssText="position:absolute;width:0;height:0";
      s.innerHTML="<defs></defs>";document.body.appendChild(s);defs=s.firstChild;}
    const id="lg"+(++n),S=2*Math.min(9,h/4),M=["1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0","0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0","0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0"];
    const f=document.createElementNS("http://www.w3.org/2000/svg","filter");
    [["id",id],["x",0],["y",0],["width",w],["height",h],["filterUnits","userSpaceOnUse"],["color-interpolation-filters","sRGB"]].forEach(([a,v])=>f.setAttribute(a,v));
    f.innerHTML=`<feImage href="${dmap(w,h,r)}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="m"/>`+
      SPLIT.map((k,i)=>`<feDisplacementMap in="SourceGraphic" in2="m" scale="${(S*k).toFixed(2)}" xChannelSelector="R" yChannelSelector="G" result="d${i}"/><feColorMatrix in="d${i}" values="${M[i]}" result="c${i}"/>`).join("")+
      `<feComposite in="c0" in2="c1" operator="arithmetic" k2="1" k3="1" result="rg"/><feComposite in="rg" in2="c2" operator="arithmetic" k2="1" k3="1"/>`;
    defs.appendChild(f);return made[key]=id;}
  function apply(el){if(!el.isConnected)return;el.style.backdropFilter="";
    const cs=getComputedStyle(el),b=cs.backdropFilter;if(off.matches||!b||b==="none")return;
    const w=Math.round(el.offsetWidth),h=Math.round(el.offsetHeight);if(w<16||h<16||w*h>700000)return;
    const r=Math.round(Math.min(parseFloat(cs.borderTopLeftRadius)||0,w/2,h/2));
    el.style.backdropFilter=b+" url(#"+filter(w,h,r)+")";}
  function add(el){if(!on||!el||els.has(el))return;els.add(el);
    if(!ro)ro=new ResizeObserver(es=>es.forEach(e=>apply(e.target)));ro.observe(el);}
  off.addEventListener?.("change",()=>els.forEach(apply));
  return {add};
})();
document.querySelectorAll("[data-lg]").forEach(LG.add);
