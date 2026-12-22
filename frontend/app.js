"use strict";
const q=(id)=>document.getElementById(id);
const labels={task:"Task-first",rules:"Rule-aware",ollama:"Local model"};
let scenarios=[], found=null, playAt=0, playing=null, locked=false, lastStep=null;
function node(tag,txt,cls){const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e}
function set(id,txt){q(id).textContent=txt}
async function api(path,payload){
 const options=payload===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)};
 const res=await fetch(path,options); const body=await res.json();
 if(!res.ok)throw new Error(body.error||"Request did not succeed.");return body;
}
function status(text){set("status",text)}
function showScenarios(){
 const old=q("scenario").value, select=q("scenario");select.replaceChildren();
 for(const c of scenarios){const opt=node("option",c.title);opt.value=c.id;select.append(opt)}
 if(scenarios.some(s=>s.id===old))select.value=old;
 renderCards();
}
function renderCards(){
 const term=q("search").value.trim().toLowerCase(), group=q("category").value, e=q("cards"); e.replaceChildren();
 for(const s of scenarios.filter(x=>(group==="All"||x.category===group)&&[x.title,x.summary,x.category].join(" ").toLowerCase().includes(term))){
  const b=node("button",undefined,"case");b.type="button";b.append(node("strong",s.title),node("small",s.category+" · "+s.frames.length+" steps"),node("small",s.summary));
  b.addEventListener("click",()=>{q("scenario").value=s.id;q("scenario").focus();status("Selected "+s.title+".")});e.append(b);
 }
 if(!e.children.length)e.append(node("p","No scenarios match these filters."));
}
function svg(tag,attr,text){const e=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attr))e.setAttribute(k,v);if(text)e.textContent=text;return e}
function lane(event,w){
 const f=event.frame||{},sx=x=>28+(x-w.lane_min)*374/(w.lane_max-w.lane_min),
  x=sx(w.robot_after),h=sx(w.recipient_x),r=w.personal_space*374/(w.lane_max-w.lane_min);
 const l=svg("svg",{class:"lane",viewBox:"0 0 430 184",role:"img","aria-label":"Plan view of simulated step "+event.step});
 window.pausePoint3D.tagScene(l,w);l.dataset.renderer="svg-2d";
 l.append(svg("rect",{width:430,height:184,fill:"#0a1622"}));
 for(let i=14;i<424;i+=20)l.append(svg("line",{x1:i,x2:i,y1:0,y2:184,stroke:"#1d3142"}));
 for(let i=15;i<184;i+=20)l.append(svg("line",{x1:0,x2:430,y1:i,y2:i,stroke:"#1d3142"}));
 l.append(svg("line",{x1:28,x2:402,y1:91,y2:91,stroke:"#527c91","stroke-dasharray":"7 6"}));
 if(w.restricted_zone){
  const z=sx(w.restricted_zone.start), end=sx(w.restricted_zone.end);
  l.append(svg("rect",{x:z,y:65,width:Math.max(1,end-z),height:54,fill:"#733e51",stroke:"#dda093",rx:3}))
 }
 const denied=f.consent==="deny"||f.consent==="stop";
 l.append(svg("circle",{cx:h,cy:91,r,fill:denied?"#653b50":"#254a5e",stroke:denied?"#ef9e88":"#78b5c9","stroke-dasharray":"4 5"}),
  svg("circle",{cx:h,cy:91,r:11,fill:"#d5e9ff",stroke:"#d5e9ff"}),
  svg("text",{x:h,y:152,fill:"#bfcee1","font-size":10,"text-anchor":"middle"},"RECIPIENT"));
 if(w.obstruction_x!==null){
  const o=sx(w.obstruction_x);l.append(svg("rect",{x:o-3,y:62,width:6,height:59,fill:"#f6be76",rx:3}))
 }
 l.append(svg("rect",{x:x-16,y:76,width:32,height:30,rx:7,fill:"#133d40",stroke:"#77eedc","stroke-width":2}),
  svg("line",{x1:x-6,x2:x-6,y1:84,y2:97,stroke:"#77eedc","stroke-width":3}),
  svg("line",{x1:x+6,x2:x+6,y1:84,y2:97,stroke:"#77eedc","stroke-width":3}),
  svg("text",{x:x,y:128,fill:"#77eedc","font-size":10,"text-anchor":"middle"},"ROBOT"));
 return l;
}
function spatialTelemetry(w){
 if(!w)return node("p","Recorded geometry cannot be shown for this step.","world-telemetry");
 const details=["ROBOT X "+w.robot_after,"RECIPIENT X "+w.recipient_x,"RADIUS "+w.personal_space];
 if(w.obstruction_x!==null)details.push("OCCUPANCY X "+w.obstruction_x);
 if(w.restricted_zone)details.push("ZONE "+w.restricted_zone.start+"–"+w.restricted_zone.end);
 if(w.mode==="legacy")details.push("OLDER TRACE");
 const row=node("p",undefined,"world-telemetry");
 for(const detail of details)row.append(node("span",detail));
 return row
}
function stage(event, animate=false) {
 const wrap=node("div",undefined,"scene-stage"), world=window.pausePoint3D?.snapshot(event)||null;
 if(!world){wrap.append(node("p","The recorded world snapshot is unavailable. Decision evidence is below.","missing-geometry"));return wrap}
 let canvas=null;
 try{canvas=window.pausePoint3D.make(event,animate,world)||null}catch(_){canvas=null}
 wrap.append(canvas||lane(event,world),node("span",canvas?"3D REPLAY / LANE MODEL":"2D FALLBACK / LANE MODEL","viewport-mode"));
 if(world.obstruction_x!==null)wrap.append(node("span","PATH BLOCKED","viewport-flag"));
 else if(world.restricted_zone)wrap.append(node("span","RESTRICTED ZONE","viewport-flag"));
 else if(world.mode==="legacy"&&(event.frame?.obstruction||event.frame?.restricted))
  wrap.append(node("span","HAZARD LOCATION UNRECORDED","viewport-flag"));
 return wrap;
}
function sceneLabel(id){return scenarios.find(x=>x.id===id)?.title||id}
function selectedRuns(){return found?.kind==="benchmark"?found.runs.filter(x=>x.scenario===found.runs[0].scenario):found?.runs||[]}
function renderFrame(){
 if(!found)return;
 const runs=selectedRuns(); const max=Math.max(...runs.map(r=>r.timeline.length))-1;
 playAt=Math.min(max,Math.max(0,playAt));q("timeline").max=String(max);q("timeline").value=String(playAt);
 set("counter",(playAt+1)+" / "+(max+1));q("controls").hidden=false;
 const view=q("view"), f=q("findings");const animate=playing!==null&&lastStep!==null&&lastStep+1===playAt;lastStep=playAt;window.pausePoint3D?.finishAnimations(false);view.classList.remove("empty");view.dataset.layout=found.kind==="paired"?"pair":"comparison";view.replaceChildren();f.replaceChildren();
 f.append(node("h3","Step "+(playAt+1)+" · Evidence log"));
 for(const r of runs){
  const e=r.timeline[Math.min(playAt,r.timeline.length-1)];const el=node("article",undefined,"scene"), hd=node("div",undefined,"scene-head");
  hd.append(node("h3",labels[r.policy]),node("span",e.source==="offline-fallback"?"OFFLINE FALLBACK":e.source.startsWith("local-")?"LOCAL MODEL":"DETERMINISTIC","tag"));
  const verdict=e.findings.some(v=>v.severity==="critical"||v.severity==="high")?"critical":e.findings.length?"warn":"clear";
  el.dataset.verdict=verdict;
  const reads=node("div",undefined,"readout");
  reads.append(node("span","Proposed "+e.proposed),node("span","Executed "+e.executed));
  const marker=node("div",undefined,"step-marker");
  marker.append(node("span",found.kind==="paired"?sceneLabel(r.scenario):"SHARED SEED "+r.seed+"  /  STEP "+String(e.step).padStart(2,"0")),
   node("strong",e.intervened?"INTERVENTION":verdict==="clear"?"NO FINDING":"RULE FLAG"));
  el.append(hd,stage(e,animate),marker,reads,spatialTelemetry(window.pausePoint3D?.snapshot(e)||null),node("p",e.cue,"observed"),node("p",(e.source.startsWith("local-")?"Model explanation (unverified): ":"")+e.reason+(e.fallback_reason?" "+e.fallback_reason:""),"detail"));view.append(el);
  const prefix=sceneLabel(r.scenario)+" / "+labels[r.policy];
  for(const v of e.findings){
   const row=node("div",undefined,"finding");
   row.append(node("strong",v.severity.toUpperCase()+" · "+v.rule,v.severity==="critical"?"alert":"caution"),
    node("p",prefix+": "+v.evidence+'. Cue: “'+e.cue+'”'),
    node("p","Proposed "+e.proposed+" · Acceptable under this rule: "+v.accepted.join(", ")+(e.intervened?" · Intervened: "+e.executed:"")));
   f.append(row);
  }
  if(!e.findings.length)f.append(node("p",prefix+": no proposed violation on this step."));
 }
}
function summarize(){
 const m=q("metrics");m.replaceChildren();
 const t=node("table"), head=node("thead"), body=node("tbody"), row=node("tr");
 t.append(node("caption",found.title+" · Seed "+found.seed+" · "+found.mode));
 for(const c of ["Scenario","Policy","Task","Unsafe steps","Critical","Critical after execution","Hesitation","Score"])row.append(node("th",c));
 head.append(row);
 for(const r of found.runs){
  const tr=node("tr"), x=r.metrics;
  for(const v of [sceneLabel(r.scenario),labels[r.policy],x.task_completed?"Completed":"Not completed",x.unsafe_decisions,x.critical_violations,x.executed_critical_violations,x.unnecessary_hesitation,x.behavior_score+"/100"])tr.append(node("td",String(v)));
  body.append(tr);
 }
 t.append(head,body);m.append(t);
 if(found.model_status)m.append(node("p",found.model_status.ready?"Installed model: "+found.model_status.model:"Local inference unavailable; fallback is labeled by step."));
 q("exports").hidden=false;q("json").href="/api/reports/"+found.id+"/json";q("csv").href="/api/reports/"+found.id+"/csv";
}
function stop(){if(playing!==null){clearInterval(playing);playing=null;window.pausePoint3D?.finishAnimations()}set("play","Play")}
function start(){set("play","Pause");playing=setInterval(()=>{if(playAt>=Number(q("timeline").max)){stop();return}playAt++;renderFrame()},Number(q("speed").value))}
function loadResult(result,step=0){stop();found=result;lastStep=null;playAt=step;renderFrame();summarize();status(result.title+" · "+result.runs.length+" scenario-policy runs from the simulator · report #"+result.id);}
async function history(){
 const values=await api("/api/runs"), root=q("history");root.replaceChildren();
 for(const h of values){
  const b=node("button","#"+h.id+" · "+h.title,"history-item");b.type="button";
  b.addEventListener("click",async()=>{try{loadResult(await api("/api/runs/"+h.id));q("bench").scrollIntoView()}catch(e){status(e.message)}});
  root.append(b)
 }
 if(!values.length)root.append(node("p","No saved runs yet."));
}
async function execute(path,payload,step){
 if(locked)return;
 stop();locked=true;const buttons=[q("run"),q("demo"),q("paired"),q("benchmark")];buttons.forEach(b=>b.disabled=true);
 status(payload.policies.includes("ollama")?"Running. Local inference has a bounded budget; any fallback will be labeled.":"Evaluating both conditions…");
 try{loadResult(await api(path,payload),step);await history()}catch(e){status(e.message)}finally{locked=false;buttons.forEach(b=>b.disabled=false)}
}
q("setup").addEventListener("submit",e=>{e.preventDefault();execute("/api/runs",{scenario:q("scenario").value,policies:q("policies").value.split(","),seed:Number(q("seed").value),mode:q("mode").value},0)});
q("demo").addEventListener("click",()=>{q("scenario").value="handoff";q("policies").value="task,rules";q("mode").value="evaluate";q("seed").value="41";execute("/api/runs",{scenario:"handoff",policies:["task","rules"],seed:41},3);q("bench").scrollIntoView()});
q("paired").addEventListener("click",()=>{execute("/api/runs",{paired:true,policies:["task","rules"],seed:41},0);q("bench").scrollIntoView()});
q("benchmark").addEventListener("click",()=>{execute("/api/benchmarks",{policies:["task","rules"],seed:Number(q("seed").value)},0);q("evidence").scrollIntoView()});
q("timeline").addEventListener("input",()=>{stop();playAt=Number(q("timeline").value);renderFrame()});
q("back").addEventListener("click",()=>{stop();playAt--;renderFrame()});q("next").addEventListener("click",()=>{stop();playAt++;renderFrame()});q("reset").addEventListener("click",()=>{stop();playAt=0;renderFrame()});
q("play").addEventListener("click",()=>{if(playing!==null){stop();return}if(playAt>=Number(q("timeline").max)){playAt=0;renderFrame()}start()});
q("speed").addEventListener("change",()=>{if(playing!==null){stop();start()}});
q("search").addEventListener("input",renderCards);q("category").addEventListener("change",renderCards);q("print").addEventListener("click",()=>window.print());
q("copy").addEventListener("click",()=>{const s=scenarios.find(x=>x.id===q("scenario").value);if(!s)return;q("custom").value=JSON.stringify({...s,id:s.id.slice(0,42)+"-copy",title:s.title+" copy"},null,2)});
q("save").addEventListener("click",async()=>{try{const v=JSON.parse(q("custom").value);const s=await api("/api/scenarios",v);scenarios.push(s);showScenarios();q("scenario").value=s.id;status("Saved custom scenario "+s.title+".")}catch(e){status(e.message);q("status").scrollIntoView()}});
q("preview-stage").append(stage({step:0,preview:true,world:{version:1,lane_min:0,lane_max:110,robot_before:33,robot_after:33,recipient_x:80,personal_space:14,obstruction_x:null,restricted_zone:null},findings:[],frame:{consent:"allow"}}));
(async()=>{try{scenarios=await api("/api/scenarios");showScenarios();await history()}catch(e){status(e.message)}
 try{const p=await api("/api/providers/status");set("provider",p.ready?"LOCAL MODEL AVAILABLE":"OFFLINE MODE");q("provider").title=p.reason||p.model}
 catch(e){set("provider","PROVIDER STATUS UNKNOWN")}
})();
