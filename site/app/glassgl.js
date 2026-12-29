/* Liquid Glass, rendered the way iyinchao/liquid-glass-studio renders it (MIT, © 2024 Charles Yin; shader math ported
   from its fragment-main.glsl, default material settings). One WebGL canvas behind the page draws the page background and
   every card's glass; a second one, between the page and the header, draws the header, tab bar and sidebar glass over the
   page (the background and the cards' glass), so content scrolling under them is covered, as under a real bar.
   Per pixel, as the studio: a rounded-rectangle distance field; inside a 20 px bezel the backdrop is bent by Snell's law
   (index 1.4, shift up to 70 px at the very edge) and split by colour (red 1.14, blue 0.86); then the tint, a Fresnel
   brightening of the rim, a glare that peaks on the top and bottom edges (the far side at 80 %), a 1 px darker edge on the
   sides and a soft shadow 10 px below (seen through the bezel only, so it never darkens the text area). Unlike the studio's default
   (no blur), the backdrop seen through the body is blurred (a Gaussian pass on a half-size copy, sigma 3 px for cards, 4 px for the
   bars) so text reads cleanly; the outer rim keeps the crisp refraction. Fresnel, glare and dark edge are scaled down from the
   studio's (--lgl-rim; dark mode most), so the edge reads as glass, not a bright outline. The tint here is thicker than the studio's
   (it starts clear): the bezel keeps 20 %, and from 7 to 14 px in the body thickens to a text plate (--lgl-card, --lgl-bar)
   so text keeps 4.5:1 over the darkest point of the background.
   It draws only when something moves (scroll, resize, a section, the appearance, a card's size), never on a timer.
   Not used, and the frosted glass of style.css stays: without WebGL, on software rendering, a slow first frame or a median frame over 16 ms in the first second,
   with Data Saver, under 3 GB of memory or 4 cores; Reduce Transparency and Increase Contrast make the glass solid */
const LGLR=(cv,front)=>{
  const o={alpha:!!front,premultipliedAlpha:true,antialias:false,depth:false,stencil:false,powerPreference:"low-power"};
  const gl=cv.getContext("webgl",o)||cv.getContext("experimental-webgl",o);if(!gl)throw 0;
  /* Every draw is a rectangle (Q, CSS px from the top left): the background, one card's shadow, one card's glass */
  const V="attribute vec2 a;uniform vec4 Q;uniform vec2 R;void main(){vec2 p=Q.xy+a*Q.zw;gl_Position=vec4(p.x/R.x*2.-1.,1.-p.y/R.y*2.,0.,1.);}";
  const COM="precision highp float;uniform vec2 R;uniform float DPR;vec2 P(){return vec2(gl_FragCoord.x,R.y*DPR-gl_FragCoord.y)/DPR;}\n";
  /* The page background: a calm topographic field (value noise, 26 levels), each level a flat tone of the page colour
     in one of four muted hues (sand, sage, stone, slate), and contour lines (every 4th a heavier index line). Drawn once per size and appearance */
  const FIELD=COM+`uniform vec3 BASE;uniform float DARK,MODE;
float hs(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),u.x),mix(hs(i+vec2(0,1)),hs(i+1.),u.x),u.y);}
float H(vec2 p){p=p/560.+vec2(11.3,4.7);float h=0.,a=.55;for(int i=0;i<3;i++){h+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+vec2(3.1,1.7);a*=.5;}return h;}
void main(){vec2 p=P();
if(MODE>.5){vec2 m=mod(floor(p/20.),2.);gl_FragColor=vec4(vec3(1.-abs(m.x-m.y)/4.),1.);return;}
float h=H(p),e=1.;vec2 g=vec2(H(p+vec2(e,0.))-H(p-vec2(e,0.)),H(p+vec2(0.,e))-H(p-vec2(0.,e)))/(2.*e);
float L=h*26.,f=fract(L),d=min(f,1.-f)/max(length(g)*26.,1e-4),k=floor(L+.5),ix=mod(k,4.)<.5?1.:0.;
float w=ix>.5?.8:.5,aa=.6/DPR,ln=1.-smoothstep(w-aa,w+aa,d),b=mod(floor(L),4.);
vec3 hu=b<.5?vec3(.028,.012,-.02):b<1.5?vec3(-.012,.016,-.006):b<2.5?vec3(.004,-.002,-.004):vec3(-.02,-.004,.026);
float t=mod(floor(L),8.)/7.-.5,r1=vn(p/650.+vec2(5.,9.));
vec3 c=DARK>.5?BASE+t*.05+hu*.55+(r1-.5)*vec3(.02,.008,-.016):BASE+t*.06+hu*1.15+(r1-.5)*vec3(.03,.012,-.03);
vec3 lc=DARK>.5?c+(ix>.5?.12:.065):c*(ix>.5?.8:.885);
gl_FragColor=vec4(mix(c,lc,ln),1.);}`;
  /* One pass of a separable Gaussian (15 taps, sigma = 3.5 taps) into a half-size texture: DIR is the step in CSS px */
  const BLR="precision highp float;uniform sampler2D T;uniform vec2 R,DIR,TS;void main(){vec2 uv=gl_FragCoord.xy/TS,st=DIR/R;vec3 c=vec3(0.);float s=0.;for(int i=-7;i<=7;i++){float f=float(i),w=exp(-f*f/24.5);c+=texture2D(T,uv+st*f).rgb*w;s+=w;}gl_FragColor=vec4(c/s,1.);}";
  /* MODE 0: the backdrop texture as it is; 1: a surface's shadow (10 px below, 25 px spread, 9 %); 2: the glass */
  const MAIN=COM+`uniform sampler2D T,B;uniform vec4 RC,RK;uniform float MODE,DARK;uniform vec3 TINT,RIM,BZ;
const float NL=1.886;
float sd(vec2 p,vec4 r,float rd,out vec2 n){vec2 h=r.zw*.5,d=p-r.xy-h,s=vec2(d.x<0.?-1.:1.,d.y<0.?-1.:1.);rd=min(rd,min(h.x,h.y));
vec2 q=abs(d)-h+rd;if(q.x>0.&&q.y>0.)n=normalize(q)*s;else if(q.x>q.y)n=vec2(s.x,0.);else n=vec2(0.,s.y);
return length(max(q,0.))+min(max(q.x,q.y),0.)-rd;}
vec3 tx(vec2 p){return texture2D(T,vec2(p.x/R.x,1.-p.y/R.y)).rgb;}
vec3 tb(vec2 p){return texture2D(B,vec2(p.x/R.x,1.-p.y/R.y)).rgb;}
vec3 tm(vec2 p,float k){return mix(tx(p),tb(p),k);}
float shd(vec2 p){vec4 r=RC;r.y+=BZ.x*.5;vec2 n;return exp(-abs(sd(p,r,RK.x,n))/(BZ.x*1.25))*.09;}
float ef(float nd){if(nd>=BZ.x)return 0.;float x=1.-max(nd,0.)/BZ.x,ti=asin(min(x*x,1.)),tt=asin(sin(ti)/1.4);return -tan(tt-ti);}
float lf(float x){return x>.00885645167?pow(x,.333333333):7.78703703704*x+.13793103448;}
float li(float x){return x>.04045?pow((x+.055)/1.055,2.4):x/12.92;}
float co(float x){return x<=.0031308?12.92*x:1.055*pow(x,.41666666666)-.055;}
const vec3 WH=vec3(.95045592705,1.,1.08905775076);
vec3 toL(vec3 c){c=clamp(c,0.,1.);vec3 x=vec3(li(c.r),li(c.g),li(c.b))*mat3(.4124,.3576,.1805,.2126,.7152,.0722,.0193,.1192,.9505)/WH;
x=vec3(lf(x.x),lf(x.y),lf(x.z));vec3 b=vec3(116.*x.y-16.,500.*(x.x-x.y),200.*(x.y-x.z));return vec3(b.x,length(b.yz),atan(b.z,b.y));}
float fi(float x){return x>.206897?x*x*x:.12841854934*(x-.137931034);}
vec3 frL(vec3 l){float w=(l.x+16.)/116.,a=l.y*cos(l.z),b=l.y*sin(l.z);vec3 x=WH*vec3(fi(w+a/500.),fi(w),fi(w-b/200.));
x=max(x*mat3(3.2406255,-1.537208,-.4986286,-.9689307,1.8757561,.0415175,.0557101,-.2040211,1.0569959),0.);return vec3(co(x.r),co(x.g),co(x.b));}
void main(){vec2 p=P();
if(MODE<.5){gl_FragColor=vec4(tx(p),1.);return;}
if(MODE<1.5){gl_FragColor=vec4(0.,0.,0.,shd(p)*RK.z);return;}
vec2 n;float d=sd(p,RC,RK.x,n),nd=-d,e=ef(nd),ta=mix(min(RK.y,.2),RK.y,smoothstep(7.,14.,nd));vec2 f=-n*e*BZ.y,q=p+(RC.xy+RC.zw*.5-p)*RK.w;
float ks=(1.-smoothstep(4.,BZ.x,nd))*BZ.z,bw=smoothstep(3.,12.,nd)*BZ.z;
vec3 c=e>0.?vec3(tm(q+f*1.14,bw).r-shd(q+f*1.14)*ks,tm(q+f,bw).g-shd(q+f)*ks,tm(q+f*.86,bw).b-shd(q+f*.86)*ks):tm(q,BZ.z)-shd(q)*ks;
vec3 o=mix(c,TINT,ta);
if(e>0.){float fr=clamp(pow(max(1.2-nd*.185185,0.),5.),0.,1.);
if(fr>0.){vec3 ft=toL(mix(vec3(1.),TINT,ta*.625));ft.x=clamp(ft.x+4.*fr,0.,100.);o=mix(o,frL(ft),fr*.14*NL*RIM.x);
vec2 g=vec2(n.x,-n.y);float a=atan(g.y,g.x);if(a<0.)a+=6.2831853;float ga=(a-.7853982)*2.;
bool far=(ga>4.712389&&ga<10.995574)||ga<-1.5707963;float gf=clamp(pow(max((.5+.5*sin(ga))*(far?.864:1.08),0.),1.1),0.,1.);
vec3 gt=toL(mix(c,TINT,ta*.625));gt.x=clamp(gt.x+150.*gf*fr*RIM.y,0.,120.);gt.y+=30.*gf*fr*RIM.y;o=mix(o,frL(gt),min(gf*fr*NL*RIM.y,1.));}}
if(nd<2.){float pr=acos(clamp(n.x*n.x-n.y*n.y,-1.,1.))/3.14159265,es=.5/DPR;
o*=1.-RIM.z*(1.-smoothstep(.2475,.75,pr))*(1.-smoothstep(max(1.-es,0.),1.+es,nd));}
float al=(1.-smoothstep(-.75/DPR,.75/DPR,d))*RK.z;gl_FragColor=vec4(o*al,al);}`;
  function prog(fs){const p=gl.createProgram();[[gl.VERTEX_SHADER,V],[gl.FRAGMENT_SHADER,fs]].forEach(([t,s])=>{const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);
      if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(h));gl.attachShader(p,h);});
    gl.bindAttribLocation(p,0,"a");gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));
    const u={};return {p,u:n=>u[n]!==undefined?u[n]:(u[n]=gl.getUniformLocation(p,n))};}
  const pf=prog(FIELD),pm=prog(MAIN),pb=prog(BLR),buf=gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
  let W=0,Hh=0,D=1;
  /* Textures: the background (bgT) and its blurred copy (bgB); the front canvas also keeps the page under the bars (pgT)
     and its blurred copy (pgB). Blurred copies are half size, through a half-size scratch texture (tmp) */
  const mkt=(s,F)=>({t:gl.createTexture(),f:gl.createFramebuffer(),w:0,h:0,s:s||1,F:F||gl.RGBA});
  const bgT=mkt(),bgB=mkt(.5),tmp=mkt(.5),cpT=mkt(1,front?0:gl.RGB),pgT=front?mkt():null,pgB=front?mkt(.5):null;
  function fit(x){gl.bindTexture(gl.TEXTURE_2D,x.t);const w=Math.ceil(cv.width*x.s),h=Math.ceil(cv.height*x.s);if(x.w===w&&x.h===h)return;x.w=w;x.h=h;
    gl.texImage2D(gl.TEXTURE_2D,0,x.F,x.w,x.h,0,x.F,gl.UNSIGNED_BYTE,null);
    [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER].forEach(k=>gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR));
    [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T].forEach(k=>gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE));
    gl.bindFramebuffer(gl.FRAMEBUFFER,x.f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,x.t,0);gl.bindFramebuffer(gl.FRAMEBUFFER,null);}
  const sw=(()=>{const x=gl.getExtension("WEBGL_debug_renderer_info");return /swiftshader|llvmpipe|software/i.test(x?gl.getParameter(x.UNMASKED_RENDERER_WEBGL):"");})();
  /* Background texture: the field at the canvas's pixel size, again on a resize or a change of appearance */
  /* Blur src into dst (both directions), only inside the clips (CSS px) when given; bl: sigma x 2 in CSS px */
  function blur(src,dst,bl,clips){fit(tmp);fit(dst);gl.useProgram(pb.p);gl.disable(gl.BLEND);gl.activeTexture(gl.TEXTURE0);
    gl.uniform4f(pb.u("Q"),0,0,W,Hh);gl.uniform2f(pb.u("R"),W,Hh);gl.uniform1i(pb.u("T"),0);
    [[src,tmp,bl/7,0],[tmp,dst,0,bl/7]].forEach(([a,b,dx,dy])=>{gl.bindFramebuffer(gl.FRAMEBUFFER,b.f);gl.viewport(0,0,b.w,b.h);gl.bindTexture(gl.TEXTURE_2D,a.t);
      gl.uniform2f(pb.u("DIR"),dx,dy);gl.uniform2f(pb.u("TS"),b.w,b.h);
      if(clips){gl.enable(gl.SCISSOR_TEST);clips.forEach(c=>{const e=dy?0:bl*1.2;sc([c[0],c[1]-e,c[2],c[3]+2*e],b.s);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);});gl.disable(gl.SCISSOR_TEST);}
      else{gl.disable(gl.SCISSOR_TEST);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);}});
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);}
  function field(base,dark,mode,bl){fit(bgT);gl.bindFramebuffer(gl.FRAMEBUFFER,bgT.f);gl.disable(gl.BLEND);gl.disable(gl.SCISSOR_TEST);
    gl.viewport(0,0,bgT.w,bgT.h);gl.useProgram(pf.p);gl.uniform4f(pf.u("Q"),0,0,W,Hh);gl.uniform2f(pf.u("R"),W,Hh);gl.uniform1f(pf.u("DPR"),D);
    gl.uniform3fv(pf.u("BASE"),base);gl.uniform1f(pf.u("DARK"),dark);gl.uniform1f(pf.u("MODE"),mode||0);
    gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.bindFramebuffer(gl.FRAMEBUFFER,null);blur(bgT,bgB,bl||6);}
  function size(w,h,dpr){D=dpr;W=w;Hh=h;const pw=Math.round(w*dpr),ph=Math.round(h*dpr);
    if(cv.width!==pw||cv.height!==ph){cv.width=pw;cv.height=ph;return true;}return false;}
  const U=(n,...v)=>gl["uniform"+v.length+"f"](pm.u(n),...v);
  function rect(q,mode,r){U("Q",...q);U("MODE",mode);if(r){U("RC",r[0],r[1],r[2],r[3]);U("RK",r[4],r[5],r[6]==null?1:r[6],(r[7]||0)*.07);}gl.drawArrays(gl.TRIANGLE_STRIP,0,4);}
  const hit=(r,c,m)=>!c||!(r[0]-m>c[0]+c[2]||r[1]-m>c[1]+c[3]||r[0]+r[2]+m<c[0]||r[1]+r[3]+m<c[1]);
  /* The page as the back canvas shows it: background, then every card's shadow, then every card's glass (c: a clip) */
  const bind=(a,b)=>{gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,b.t);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,a.t);};
  function page(cards,c){bind(bgT,bgB);rect([0,0,W,Hh],0);
    cards.forEach(r=>{if(hit(r,c,80))rect([r[0]-70,r[1]-60,r[2]+140,r[3]+140],1,r);});
    cards.forEach(r=>{if(hit(r,c,2))rect([r[0]-1,r[1]-1,r[2]+2,r[3]+2],2,r);});}
  const sc=(c,s)=>{const k=D*(s||1),y=Math.max(0,c[1]),h=Math.min(Hh,c[1]+c[3])-y;gl.scissor(Math.floor(c[0]*k),Math.floor((Hh-y-h)*k),Math.ceil(c[2]*k)+1,Math.ceil(h*k)+1);};
  /* cards and bars: [[x,y,w,h,radius,tint]...] in CSS px from the canvas's top left. hb: the bottom of the header,
     above which the front canvas covers the page (content scrolls under the bar, not through it) */
  const prep=(tint,dark,rim)=>{gl.useProgram(pm.p);U("R",W,Hh);U("DPR",D);U("DARK",dark);gl.uniform3fv(pm.u("TINT"),tint);gl.uniform3fv(pm.u("RIM"),rim);
    gl.uniform1i(pm.u("T"),0);gl.uniform1i(pm.u("B"),1);U("BZ",20,70.71,1);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);};
  function draw(cards,bars,tint,dark,hb,rim,bb,bt){prep(tint,dark,rim);
    gl.viewport(0,0,cv.width,cv.height);gl.disable(gl.SCISSOR_TEST);
    if(!front){page(cards,null);lens(bt,rim);return;}
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);if(!bars.length&&!(hb>0))return;
    /* The page under the bars, into a texture: only around each bar (as far as its bezel can reach) and under the header */
    fit(pgT);gl.bindFramebuffer(gl.FRAMEBUFFER,pgT.f);gl.enable(gl.SCISSOR_TEST);
    const clips=bars.map(r=>[r[0]-80,r[1]-80,r[2]+160,r[3]+160]);if(hb>0)clips.push([0,0,W,hb+24]);
    clips.forEach(c=>{sc(c);page(cards,c);});
    gl.disable(gl.SCISSOR_TEST);blur(pgT,pgB,bb||8,clips);prep(tint,dark,rim);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,cv.width,cv.height);bind(pgT,pgB);gl.enable(gl.SCISSOR_TEST);
    if(hb>0){sc([0,0,W,hb]);rect([0,0,W,hb],0);}gl.disable(gl.SCISSOR_TEST);
    bars.forEach(r=>rect([r[0]-70,r[1]-60,r[2]+140,r[3]+140],1,r));
    bars.forEach(r=>rect([r[0]-1,r[1]-1,r[2]+2,r[3]+2],2,r));lens(bt,rim);}
  /* Buttons and moving pills: the clearest glass (no tint, no blur, no shadow: they sit in a card or a bar, not above it)
     over what is already drawn here, so first that is copied around each one. The bezel is scaled to the button (at most 35 % of its short side, the studio's
     20 px on large ones; the shift with it); pressed (r[7]: 0..1) the rim brightens and the middle magnifies up to 7 %; hovered (r[8]) the rim brightens a little */
  function lens(bt,rim){if(!bt||!bt.length)return;fit(cpT);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindTexture(gl.TEXTURE_2D,cpT.t);
    const th=r=>Math.min(20,Math.min(r[2],r[3])*.35);
    bt.forEach(r=>{const m=th(r)*4+2,x0=Math.max(0,Math.floor((r[0]-m)*D)),y0=Math.max(0,Math.floor((Hh-r[1]-r[3]-m)*D)),
      x1=Math.min(cv.width,Math.ceil((r[0]+r[2]+m)*D)),y1=Math.min(cv.height,Math.ceil((Hh-r[1]+m)*D));if(x1>x0&&y1>y0)gl.copyTexSubImage2D(gl.TEXTURE_2D,0,x0,y0,x0,y0,x1-x0,y1-y0);});
    bind(cpT,cpT);gl.enable(gl.SCISSOR_TEST);
    bt.forEach(r=>{const t=th(r),k=1+.9*r[7]+.35*r[8];U("BZ",t,70.71*t/20,0);U("RIM",rim[0]*k,rim[1]*k,rim[2]);sc(r[9]);rect([r[0]-1,r[1]-1,r[2]+2,r[3]+2],2,r);});
    gl.disable(gl.SCISSOR_TEST);U("BZ",20,70.71,1);gl.uniform3fv(pm.u("RIM"),rim);}
  const lost=()=>gl.isContextLost();
  return {size,field,draw,sw,lost,gl,kill:()=>{const x=gl.getExtension("WEBGL_lose_context");if(x)x.loseContext();}};
};
/* The page: which surfaces are glass, where they are, and when to draw */
(()=>{if(!document.getElementById("main"))return;
  const root=document.documentElement,force=(location.search.match(/[?&]glass=(\w+)/)||[])[1],cn=navigator.connection;
  const lite=(cn&&cn.saveData)||(navigator.deviceMemory&&navigator.deviceMemory<3)||(navigator.hardwareConcurrency&&navigator.hardwareConcurrency<4);
  const solid=matchMedia("(prefers-reduced-transparency: reduce), (prefers-contrast: more)");
  if(force==="css"||(lite&&force!=="gl"))return;
  let bk=null,fr=null,raf=0,busy=0,theme=null,ro=null,mo=null;let PF=null,PF0=0;const PX=new Uint8Array(4);const RAD=new WeakMap();
  const mk=c=>{const e=document.createElement("canvas");e.className="lgc "+c;e.setAttribute("aria-hidden","true");document.body.prepend(e);return e;};
  const rgb=s=>{s=s.trim();if(s[0]==="#"){if(s.length<7)s="#"+[...s.slice(1)].map(c=>c+c).join("");return [1,3,5].map(i=>parseInt(s.slice(i,i+2),16)/255);}const m=s.match(/[\d.]+/g)||[0,0,0];return m.slice(0,3).map(v=>v/255);};
  function readTheme(){const cs=getComputedStyle(root),b=rgb(cs.getPropertyValue("--bg-grouped")),t=rgb(cs.getPropertyValue("--bg-cell"));
    const dark=(b[0]*.2126+b[1]*.7152+b[2]*.0722)<.4?1:0;
    const nv=(k,d)=>{const v=cs.getPropertyValue(k).trim().split(/\s+/).map(parseFloat);return d.map((x,i)=>isNaN(v[i])?x:v[i]);};
    const [bc,bb]=nv("--lgl-blur",[6,8]);
    SR=parseFloat(cs.getPropertyValue("--lgl-sel"))||0;
    return {b,t,dark,card:parseFloat(cs.getPropertyValue("--lgl-card"))||.4,bar:parseFloat(cs.getPropertyValue("--lgl-bar"))||.45,rim:nv("--lgl-rim",[1,1,.6]),bc,bb};}
  const rad=el=>{let r=RAD.get(el);if(r==null){r=parseFloat(getComputedStyle(el).borderTopLeftRadius)||0;RAD.set(el,r);}return r;};
  const GL=".panel,details.box";
  function cards(H){const out=[];document.querySelectorAll(GL).forEach(el=>{if(el.parentElement.closest(GL))return;
      const r=el.getBoundingClientRect();if(r.width<16||r.height<16||r.bottom<-60||r.top>H+60)return;out.push([r.left,r.top,r.width,r.height,rad(el),theme.card]);});
    return out.sort((a,b)=>Math.abs(a[1]+a[3]/2-H/2)-Math.abs(b[1]+b[3]/2-H/2)).slice(0,20);}
  /* Bars: the header, the phone tab bar and the sidebar, each at its current opacity, so the glass fades and slides with them */
  function bars(){const out=[],tb=document.querySelector(".topbg");let hb=0;
    if(tb){const r=tb.getBoundingClientRect();if(r.height>8){out.push([r.left,r.top,r.width,r.height,rad(tb),theme.bar,1]);hb=r.bottom;}}
    [document.getElementById("tabrow"),document.getElementById("side")].forEach(el=>{if(!el)return;const cs=getComputedStyle(el),a=+cs.opacity;
      if(cs.position!=="fixed"||cs.visibility==="hidden"||a<.01)return;const r=el.getBoundingClientRect();if(r.width>16&&r.right>0&&r.left<innerWidth)out.push([r.left,r.top,r.width,r.height,rad(el),theme.bar,a]);});
    return [out,hb];}
  /* Clear glass buttons and the selection pills (motion.js, at rest and moving) drawn by the canvases: in the header and sidebar by the front one,
     in cards by the back one; not in the menu, the sheet or the map (CSS draws those). [x,y,w,h,radius,tint 0,alpha,press,hover,clip] */
  const GB=".sbt,#more,.seg,.ib,.srct,.onmap,.more,.chip,.hreset";let SR=0;
  function btns(H){const f=[],b=[],V=innerWidth;
    const add=(el,a,k,hv,rr)=>{const r=el.getBoundingClientRect();if(r.width<8||r.bottom<0||r.top>H||r.right<0||r.left>V)return;
      const z=el.__g;let o=a;for(let x=k==null?el:el.parentElement;x&&x!==z.c;x=x.parentElement)o*=+getComputedStyle(x).opacity;o*=+getComputedStyle(z.c).opacity;if(o<.01)return;
      const c=(el.closest(".hscroll,.sd,#tabrow")||z.c).getBoundingClientRect();
      (z.f?f:b).push([r.left,r.top,r.width,r.height,Math.min(rr||rad(el),r.height/2,r.width/2),0,o,k==null?Math.max(0,Math.min(1,(1-(parseFloat(getComputedStyle(el).scale)||1))*20)):k,hv,[c.left,c.top,c.width,c.height]]);};
    const cls=el=>{if(el.__g===undefined){const c=el.closest(".menu,dialog,#mapc")?null:el.closest(".top,.side,.panel,details.box");
      el.__g=c&&{c,f:!c.matches(".panel,details.box")};if(el.__g&&el.matches(GB))el.classList.add("g");}return el.__g;};
    document.querySelectorAll(GB).forEach(el=>{if(!cls(el)||getComputedStyle(el).visibility==="hidden")return;
      add(el,1,null,el.getAttribute("aria-pressed")==="true"||el.getAttribute("aria-expanded")==="true"||el.matches(":hover")?1:0);});
    /* Selection lenses (motion.js pills), at rest and moving: clear glass at the pill's current (stretched) rect; magnified while moving */
    if(typeof MO=="object")MO.P.forEach(p=>{if(p.on&&!p.el.hidden&&cls(p.el)){p.el.classList.add("g");add(p.el,1,p.m,SR,p.R);}});
    return [f,b];}
  function sizeAll(){const w=innerWidth,h=Math.max(innerHeight,bk.c.clientHeight||0);let d=Math.min(devicePixelRatio||1,2);
    if(w*h*d*d>3.2e6)d=Math.sqrt(3.2e6/(w*h));let ch=false;[bk,fr].forEach(x=>{if(x.r.size(w,h,d))ch=true;});return ch;}
  function all(){const H=bk.c.clientHeight,c=cards(H),[b,hb]=bars(),[gf,gb]=btns(H);
    bk.r.draw(c,[],theme.t,theme.dark,0,theme.rim,0,gb);fr.r.draw(c,b,theme.t,theme.dark,hb,theme.rim,theme.bb,gf);}
  function frame(){raf=0;if(document.visibilityState!=="visible")return;
    if(bk.r.lost()||fr.r.lost()){stop();return;}
    if(sizeAll()||!theme.done){[bk,fr].forEach(x=>x.r.field(theme.b,theme.dark,0,theme.bc));theme.done=1;}
    if(PF){const t0=performance.now();all();bk.r.gl.readPixels(0,0,1,1,bk.r.gl.RGBA,bk.r.gl.UNSIGNED_BYTE,PX);fr.r.gl.readPixels(0,0,1,1,fr.r.gl.RGBA,fr.r.gl.UNSIGNED_BYTE,PX);
      PF.push(performance.now()-t0);if(PF.length>=8||performance.now()-PF0>1200){const m=PF.slice().sort((a,b)=>a-b)[PF.length>>1];PF=null;if(m>16){stop();return;}}}
    else all();
    if(busy>performance.now())req();}
  const req=()=>{if(!raf&&bk)raf=requestAnimationFrame(frame);};
  const burst=ms=>{busy=Math.max(busy,performance.now()+ms);req();};
  const retheme=()=>{if(!bk)return;theme=readTheme();burst(200);};
  function stop(){if(raf)cancelAnimationFrame(raf);raf=0;root.classList.remove("lgw");
    [bk,fr].forEach(x=>{if(x){x.r.kill();x.c.remove();}});bk=fr=null;if(ro)ro.disconnect();if(mo)mo.disconnect();}
  function start(){if(bk||solid.matches)return;
    try{const a=mk("lgb"),b=mk("lgf");bk={c:a,r:LGLR(a,false)};fr={c:b,r:LGLR(b,true)};}catch(e){stop();return;}
    if((bk.r.sw||fr.r.sw)&&force!=="gl"){stop();return;}
    theme=readTheme();sizeAll();
    /* After a first frame (which also compiles on some drivers), a frame slower than 25 ms means this GPU would stutter
       while scrolling: keep the frosted glass */
    [bk,fr].forEach(x=>x.r.field(theme.b,theme.dark,0,theme.bc));theme.done=1;
    const once=()=>{const px=new Uint8Array(4);all();
      [bk,fr].forEach(x=>x.r.gl.readPixels(0,0,1,1,x.r.gl.RGBA,x.r.gl.UNSIGNED_BYTE,px));};
    once();const t0=performance.now();once();
    if(performance.now()-t0>(force==="gl"?1e9:25)){stop();return;}
    root.classList.add("lgw");
    /* Then for about a second the first frames are timed (each waits for the GPU): if the median frame takes over 16 ms,
       this device would drop frames while scrolling, so the frosted glass of style.css takes over */
    if(force!=="gl"){PF=[];PF0=performance.now();}
    ro=new ResizeObserver(()=>burst(120));ro.observe(document.body);document.querySelectorAll(GL+",.topbg,#tabrow,#side").forEach(e=>ro.observe(e));
    window.LGB=burst;
    mo=new MutationObserver(m=>{if(m.some(x=>x.attributeName==="data-theme"))retheme();burst(600);});
    mo.observe(root,{attributes:true,attributeFilter:["data-theme","data-tab","data-side","data-hd","lang","dir"]});
    burst(PF?1300:300);
    if(force==="gl")window.__lglT=f=>{const g=[bk.r.gl,fr.r.gl],px=new Uint8Array(4),t0=performance.now();if(f)theme.done=0;raf=1;frame();raf=0;
      g.forEach(x=>x.readPixels(0,0,1,1,x.RGBA,x.UNSIGNED_BYTE,px));return performance.now()-t0;};}
  addEventListener("scroll",req,{passive:true});
  addEventListener("resize",()=>{if(bk){document.querySelectorAll(GL+",.topbg,#tabrow,#side").forEach(e=>RAD.delete(e));burst(200);}},{passive:true});
  addEventListener("pointerup",()=>burst(500),{passive:true});
  document.addEventListener("toggle",()=>burst(300),true);
  document.addEventListener("visibilitychange",req);
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change",retheme);
  solid.addEventListener?.("change",()=>{if(solid.matches)stop();else start();});
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>burst(200));
  /* After the first paint, so the page shows at once with the frosted glass */
  const go=()=>(window.requestIdleCallback||(f=>setTimeout(f,200)))(start,{timeout:1500});
  if(document.readyState==="complete")go();else addEventListener("load",go);
})();
