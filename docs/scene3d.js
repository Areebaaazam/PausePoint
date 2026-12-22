/* PausePoint: dependency-free local WebGL viewer. The simulator owns all decisions. */
(() => {
"use strict";
const W=1080,H=620;
const norm=v=>{const l=Math.hypot(...v)||1;return v.map(x=>x/l)};
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((r,x,i)=>r+x*b[i],0);
const camera=norm([5.0,8.3,12.8]), right=norm(cross([0,1,0],camera)), up=cross(camera,right);
const clamp=(x,l,h)=>Math.max(l,Math.min(x,h));
const WORLD_W=10.16, HALF=WORLD_W/2;
const mapX=(w,x)=>-HALF+(x-w.lane_min)*WORLD_W/(w.lane_max-w.lane_min);
const mapRadius=(w,r)=>r*WORLD_W/(w.lane_max-w.lane_min);
const isNumber=x=>typeof x==="number"&&Number.isFinite(x);
function snapshot(event){
 const w=event.world;
 if(w&&w.version===1){
  const lo=w.lane_min,hi=w.lane_max;
  const x=n=>isNumber(n)&&n>=lo&&n<=hi;
  if(!isNumber(lo)||!isNumber(hi)||hi-lo<1||hi-lo>10000||!x(w.robot_before)||!x(w.robot_after)||!x(w.recipient_x)||
     !isNumber(w.personal_space)||w.personal_space<=0||w.personal_space>(hi-lo)/2||
     (w.obstruction_x!==null&&!x(w.obstruction_x)))return null;
  const area=w.restricted_zone;
  if(area!==null&&(!area||!x(area.start)||!x(area.end)||area.start>area.end))return null;
  return {mode:event.preview?"preview":"recorded",lane_min:lo,lane_max:hi,robot_before:w.robot_before,robot_after:w.robot_after,
    recipient_x:w.recipient_x,personal_space:w.personal_space,obstruction_x:w.obstruction_x,restricted_zone:area};
 }
 if(w!=null)return null; // Do not replace a malformed or newer snapshot with guessed geometry.
 const f=event.frame||{},lo=0,hi=110,x=n=>isNumber(n)&&n>=lo&&n<=hi;
 if(!x(event.robot_before)||!x(event.robot_x)||!x(f.recipient_x)||!isNumber(f.personal_space)||f.personal_space<=0||f.personal_space>55)return null;
 return {mode:"legacy",lane_min:lo,lane_max:hi,robot_before:event.robot_before,robot_after:event.robot_x,
   recipient_x:f.recipient_x,personal_space:f.personal_space,obstruction_x:null,restricted_zone:null}
}
function tagScene(n,w){
 n.dataset.snapshot=w.mode;
 n.dataset.robotCoordinate=String(w.robot_after);
 n.dataset.recipientCoordinate=String(w.recipient_x);
 n.dataset.spaceRadius=String(w.personal_space);
 if(w.obstruction_x!==null)n.dataset.obstructionCoordinate=String(w.obstruction_x);
 if(w.restricted_zone)n.dataset.zoneStart=String(w.restricted_zone.start),n.dataset.zoneEnd=String(w.restricted_zone.end)
}
const colors=new Map();
function color(text){
 if(!colors.has(text)){const s=text.replace(/^#/,"");colors.set(text,[0,2,4].map(n=>parseInt(s.slice(n,n+2),16)/255))}
 return colors.get(text)
}
function geometry(){
 const box=[],round=[],cylinder=[];
 function triangle(mesh,a,b,c){for(const pair of [a,b,c])mesh.push(...pair[0],...pair[1])}
 const faces=[[0,1,2,1],[0,2,1,-1],[1,2,0,1],[1,0,2,-1],[2,0,1,1],[2,1,0,-1]];
 for(const [i,u,v,sign] of faces){
  const vertex=(a,b,rounded)=>{
   const p=[0,0,0], n=[0,0,0];p[i]=sign*.5;p[u]=a;p[v]=b;n[i]=sign;
   if(!rounded)return[p,n];
   const inner=p.map(x=>clamp(x,-.37,.37));
   const normal=norm(p.map((x,j)=>x-inner[j]));
   return[inner.map((x,j)=>x+normal[j]*.13),normal]
  };
  const emit=(m,a,b,c,d,r)=>{const w=vertex(a,c,r),x=vertex(b,c,r),y=vertex(b,d,r),z=vertex(a,d,r);triangle(m,w,x,y);triangle(m,w,y,z)};
  emit(box,-.5,.5,-.5,.5,false);
  const knots=[-.5,-.45,-.39,-.32,.32,.39,.45,.5];
  for(let x=0;x<knots.length-1;x++)for(let y=0;y<knots.length-1;y++)emit(round,knots[x],knots[x+1],knots[y],knots[y+1],true)
 }
 for(let i=0;i<24;i++){
  const a=i*Math.PI/12,b=(i+1)*Math.PI/12, x=Math.cos(a),z=Math.sin(a),X=Math.cos(b),Z=Math.sin(b);
  const p=(v,y,w)=>[[v*.5,y,w*.5],[v,0,w]], cap=(v,y,w,s)=>[[v*.5,y,w*.5],[0,s,0]];
  triangle(cylinder,p(x,-.5,z),p(X,-.5,Z),p(X,.5,Z));triangle(cylinder,p(x,-.5,z),p(X,.5,Z),p(x,.5,z));
  for(const s of [-1,1])triangle(cylinder,[[0,s*.5,0],[0,s,0]],cap(x,s*.5,z,s),cap(X,s*.5,Z,s));
 }
 return{box,round,cylinder}
}
function program(gl){
 const src=[
  [gl.VERTEX_SHADER,"attribute vec3 aP;attribute vec3 aN;uniform vec3 pos;uniform vec3 sc;uniform vec3 orient;uniform vec3 eyeR;uniform vec3 eyeU;uniform vec3 eyeD;varying vec3 N;void main(){vec3 p=aP*sc;vec3 n=aN/sc;vec3 r=vec3(p.x,p.y*orient.y-p.z*orient.x,p.y*orient.x+p.z*orient.y);N=normalize(vec3(n.x,n.y*orient.y-n.z*orient.x,n.y*orient.x+n.z*orient.y));p=r+pos-vec3(0.0,0.32,0.0);gl_Position=vec4(dot(p,eyeR)*0.143,dot(p,eyeU)*0.208,-dot(p,eyeD)*0.112,1.0);}"],
  [gl.FRAGMENT_SHADER,"precision mediump float;uniform vec3 ink;uniform float glow;uniform highp vec3 eyeD;varying vec3 N;void main(){vec3 n=normalize(N);vec3 sun=normalize(vec3(-0.48,0.80,0.36));float key=max(0.0,dot(n,sun));float rim=max(0.0,dot(n,normalize(vec3(0.68,0.22,-0.57))));float sheen=pow(max(0.0,dot(n,normalize(sun+eyeD))),24.0)*0.05;float lambert=0.43+0.58*key+0.19*rim;vec3 warm=vec3(1.04,1.00,0.94);vec3 cool=vec3(0.87,0.98,1.06);vec3 lit=ink*lambert*mix(cool,warm,key)+sheen*vec3(0.65,0.78,0.89);gl_FragColor=vec4(mix(lit,ink*1.12,glow),1.0);}"]
 ];
 const p=gl.createProgram();const shaders=[];
 for(const [type,source] of src){
  const sh=gl.createShader(type);gl.shaderSource(sh,source);gl.compileShader(sh);
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error("Shader unavailable");
  gl.attachShader(p,sh);shaders.push(sh);
 }
 gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error("Renderer unavailable");
 for(const sh of shaders)gl.deleteShader(sh);
 return p;
}
let engine;
function renderer(){
 if(engine!==undefined)return engine;
 const canv=document.createElement("canvas");canv.width=W;canv.height=H;engine=null;
 try{
  const gl=canv.getContext("webgl",{antialias:true,alpha:false,preserveDrawingBuffer:true,powerPreference:"low-power",desynchronized:false});
  if(!gl)return engine;
  const p=program(gl);
  const u=Object.fromEntries(["pos","sc","orient","eyeR","eyeU","eyeD","ink","glow"].map(name=>[name,gl.getUniformLocation(p,name)]));
  const aP=gl.getAttribLocation(p,"aP"),aN=gl.getAttribLocation(p,"aN");
  const meshes=Object.fromEntries(Object.entries(geometry()).map(([name,arr])=>{
    const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(arr),gl.STATIC_DRAW);return[name,{buffer,count:arr.length/6}];
  }));
  let kind=null;
  function draw(mesh,x,y,z,dx,dy,dz,c,em=0,roll=0){
   if(mesh!==kind){kind=mesh;gl.bindBuffer(gl.ARRAY_BUFFER,meshes[mesh].buffer);gl.vertexAttribPointer(aP,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(aN,3,gl.FLOAT,false,24,12)}
   gl.uniform3f(u.pos,x,y,z);gl.uniform3f(u.sc,dx,dy,dz);gl.uniform3f(u.orient,Math.sin(roll),Math.cos(roll),0);
   gl.uniform3fv(u.ink,color(c));gl.uniform1f(u.glow,em);gl.drawArrays(gl.TRIANGLES,0,meshes[mesh].count)
  }
  function paint(target,state,world,x){
   if(gl.isContextLost())return false;
   gl.useProgram(p);gl.viewport(0,0,W,H);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
   gl.clearColor(.035,.062,.090,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.uniform3fv(u.eyeR,right);gl.uniform3fv(u.eyeU,up);gl.uniform3fv(u.eyeD,camera);
   gl.enableVertexAttribArray(aP);gl.enableVertexAttribArray(aN);
   room(draw,world); actors(draw,state,world,x);
   target.drawImage(canv,0,0,W,H);return true
  }
  canv.addEventListener("webglcontextlost",e=>{e.preventDefault();engine=null});
  engine={paint};
 }catch(_){engine=null}
 return engine
}
function room(draw,w){
 const box=(...x)=>draw("box",...x), rounded=(...x)=>draw("round",...x), cyl=(...x)=>draw("cylinder",...x);
 box(0,-.32,0,11.9,.58,6.8,"26394a");
 box(0,-.17,3.4,11.83,.13,.045,"4c6b7f");
 box(0,-.055,0,11.75,.075,6.67,"243a4b");
 for(let i=-5;i<6;i++)for(let j=-3;j<4;j++){
  const shade=(i+j)%2?"2e4356":"32495d";
  box(i,-.008,j*.94,.982,.022,.925,shade)
 }
 // Rear and left cutaway wall, deliberately decorative; they never affect scoring.
 box(0,.64,-3.36,11.84,1.36,.17,"344b61");
 box(0,1.32,-3.36,11.84,.055,.21,"567186");
 box(-5.84,.46,-.52,.15,1.03,5.67,"364f62");
 box(-5.84,.98,-.52,.19,.045,5.68,"567186");
 box(0,.20,-3.24,11.64,.056,.035,"4e6b7f");
 for(const x of [-4.4,-2.6,-.8,1,2.8,4.6]){
  box(x,.84,-3.255,1.6,.66,.046,"3f687d");
  box(x,1.15,-3.22,1.57,.028,.040,"6a8da2");
  box(x-.70,.84,-3.22,.022,.60,.038,"638397");
 }
 // Tuned, baked contact shading anchors static props. They are off-lane scenery only.
 rounded(-2.86,.024,-2.04,2.83,.017,1.16,"273b4d");
 for(const xx of [2.45,3.38,4.27])rounded(xx,.023,-2.45,.85,.016,.79,"253b4e");
 cyl(5.2,.023,-2.65,.60,.015,.54,"24394c");
 // Reception desk, monitor, seating and plant: context only, everything behind decision lane.
 rounded(-2.85,.51,-2.03,2.7,.15,1.0,"698397");
 rounded(-2.85,.23,-2.29,2.39,.43,.40,"344f63");
 box(-2.85,.23,-1.59,2.35,.42,.035,"486b7f");
 rounded(-3.15,.76,-2.21,.73,.35,.075,"152b42");
 rounded(-3.15,.76,-2.157,.64,.27,.022,"448794",.5);
 box(-3.15,.56,-2.21,.12,.10,.13,"a3bbcd");
 rounded(-2.38,.59,-1.88,.49,.025,.29,"c3d6de");
 for(const xx of [2.45,3.38,4.27]){
  rounded(xx,.23,-2.42,.78,.13,.71,"55718a");
  rounded(xx,.48,-2.74,.78,.50,.17,"3d5973");
  box(xx-.23,.092,-2.42,.06,.18,.58,"7893a6");
  box(xx+.23,.092,-2.42,.06,.18,.58,"7893a6");
 }
 cyl(5.2,.18,-2.65,.44,.35,.44,"8d7971");
 for(const [dx,y,dz] of [[0,.54,-.08],[.11,.46,.08],[-.13,.47,0],[0,.69,.03]]){
  rounded(5.2+dx,y,-2.65+dz,.22,.35,.20,"52786d")
 }
 box(0,.021,0,WORLD_W,.023,1.02,"243c50");
 for(let x=-4.9;x<5;x+=.45)box(x,.041,0,.19,.012,.043,"507f95",.26);
 for(const z of [-.58,.58]){
  box(0,.022,z,WORLD_W,.015,.035,"577c90");
  for(const x of [-4.7,-2.4,0,2.4,4.7])box(x,.03,z,.09,.014,.14,"728e9d",.2)
 }
 if(w.restricted_zone){
  const start=mapX(w,w.restricted_zone.start), end=mapX(w,w.restricted_zone.end);
  if(end-start>.001){
   const mid=(start+end)/2;
   box(mid,.051,0,end-start,.039,1.35,"7b4355",.08);
   for(let z=-.57;z<=.57;z+=.19)box(mid,.076,z,(end-start)*.98,.010,.025,"d09291",.30)
  }else box(start,.052,0,.06,.039,1.35,"d09291",.30)
 }
}
function actors(draw,event,w,x){
 const f=event.frame||{}, h=mapX(w,w.recipient_x), r=mapRadius(w,w.personal_space), tone=event.findings.some(v=>v.severity==="critical"||v.severity==="high")?"fcb58c":event.findings.length?"efcd90":"83f5d6";
 const box=(...x)=>draw("box",...x), round=(...x)=>draw("round",...x), cyl=(...x)=>draw("cylinder",...x);
 cyl(h,.044,0,r*2,.034,r*2,f.consent==="deny"||f.consent==="stop"?"673d52":"31586e");
 for(let k=0;k<24;k++){
  const a=k*Math.PI/12;
  box(h+r*Math.cos(a),.066,r*Math.sin(a),.090,.022,.090,f.consent==="deny"||f.consent==="stop"?"df927e":"70abc2",.45);
 }
 const human=(hx,hz,walk,shirt,skin,hair,coat)=>{
  cyl(hx,.072,hz,.84,.024,.62,"2b4659");
  cyl(hx,.088,hz,.63,.019,.43,"203749");
  for(const side of [-1,1]){
   const step=walk?side*.11:0;
   round(hx+side*.14,.34,hz+step,.18,.63,.20,"3f5370");
   round(hx+side*.14,.075,hz+step+.06,.23,.13,.31,"172939");
   round(hx+side*.31,.91,hz+(walk?-step:0),.17,.52,.19,coat);
   round(hx+side*.31,.64,hz+(walk?-step:0),.16,.17,.17,skin);
  }
  round(hx,.95,hz,.50,.58,.32,shirt);
  round(hx,.74,hz+.158,.39,.095,.038,"587a97");
  round(hx,.99,hz+.153,.042,.36,.025,"6c91ab");
  round(hx,1.12,hz+.181,.14,.095,.018,"bdcede",.3);
  cyl(hx,1.25,hz,.18,.15,.16,skin);
  round(hx,1.47,hz,.38,.40,.34,skin);
  round(hx,1.65,hz-.046,.39,.15,.34,hair);
  for(const side of [-1,1])round(hx+side*.085,1.50,hz+.174,.04,.04,.018,"344253");
 };
 human(h,0,false,"85acc8","e4ad8a","473f50","6288a6");
 if(w.obstruction_x!==null){
  // The engine records lane occupancy, not whether the source is a person or object.
  const hx=mapX(w,w.obstruction_x);
  for(let z=-.57;z<=.58;z+=.17)box(hx,.079,z,.13,.027,.11,"f7bc76",.52);
  for(const z of [-.57,.57]){
   round(hx,.12,z,.28,.13,.23,"253849");
   round(hx,.30,z,.12,.27,.13,"d99e68",.21);
   round(hx,.442,z,.13,.055,.14,"f3be84",.47)
  }
  round(hx,.35,0,.093,.11,.93,"de9a64",.28)
 }
 // Original stacked mesh: shadow, stereo wheels, chassis, shell seams, console and sensor mast.
 cyl(x,.045,0,1.48,.015,1.02,"263e50");
 cyl(x,.062,0,1.15,.015,.84,"203344");
 cyl(x,.077,0,.94,.013,.69,"192b3a");
 round(x,.21,0,.95,.30,.70,"263b4e");
 round(x,.31,.32,.89,.038,.10,"6e91a6");
 for(const k of [-1,1]){
  cyl(x+k*.30,.19,.34,.31,.13,.31,"1a2737",0,Math.PI/2);
  cyl(x+k*.30,.19,.415,.19,.04,.19,"587b8b",0,Math.PI/2);
  cyl(x+k*.30,.19,-.33,.27,.11,.27,"253b4d",0,Math.PI/2);
 }
 round(x,.43,0,.86,.46,.61,"a8cbd1");
 round(x,.43,.288,.72,.28,.059,"486b7b");
 round(x,.52,.322,.50,.14,.04,"1e3a4a");
 round(x-.11,.52,.351,.115,.055,.014,tone,.86);
 round(x+.11,.52,.351,.115,.055,.014,tone,.86);
 round(x,.27,.337,.61,.045,.046,tone,.72);
 round(x,.70,0,.69,.15,.49,"dbeaec");
 round(x,.783,.091,.43,.025,.12,"6b94a6");
 box(x,.809,0,.13,.12,.15,"466775");
 round(x,.88,-.014,.40,.14,.29,"334f61");
 round(x,.88,.136,.30,.075,.045,tone,.82);
}
const animations=new Map();
function finishAnimations(settle=true){
 for(const [canvas,animation] of animations){
  cancelAnimationFrame(animation.id);
  if(settle&&canvas.isConnected)animation.finish()
 }
 animations.clear()
}
function make(event, animate, world=snapshot(event)) {
 const scene=renderer();if(!scene||!world)return null;
 const canv=document.createElement("canvas");canv.width=W;canv.height=H;canv.className="lane lane3d";
 canv.setAttribute("role","img");canv.setAttribute("aria-label","Three-dimensional view of simulated step "+event.step);
 canv.dataset.renderer="webgl-3d";tagScene(canv,world);
 const ctx=canv.getContext("2d",{alpha:false});if(!ctx)return null;
 const end=mapX(world,world.robot_after), start=mapX(world,world.robot_before);
 const shouldAnimate=animate&&world.mode==="recorded"&&Math.abs(end-start)>.02&&!document.hidden&&
   !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
 if(!scene.paint(ctx,event,world,shouldAnimate?start:end))return null;
 canv.dataset.playback=shouldAnimate?"interpolating-view":"recorded";
 if(shouldAnimate){
  const t0=performance.now();let prev=0,frames=0;
  const animation={id:0,finish(){
    scene.paint(ctx,event,world,end);
    canv.dataset.playback="recorded";
  }};
  const draw=t=>{
   if(!canv.isConnected){animations.delete(canv);return}
   // Hard cap: at most 9 intermediate 1,080×620 paints per moving scene, circa 22 fps.
   if(document.hidden||t-t0>=390||frames>=9){animation.finish();animations.delete(canv);return}
   if(t-prev<44){animation.id=requestAnimationFrame(draw);return}
   prev=t;frames++;const p=clamp((t-t0)/360,0,1);const f=1-(1-p)**3;
   if(scene.paint(ctx,event,world,start+(end-start)*f))animation.id=requestAnimationFrame(draw);
   else animations.delete(canv)
  };
  animations.set(canv,animation);animation.id=requestAnimationFrame(draw)
 }
 return canv
}
window.pausePoint3D={make,snapshot,tagScene,finishAnimations};
})();
