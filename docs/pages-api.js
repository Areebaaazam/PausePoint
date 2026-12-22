"use strict";
// Static replay adapter: only consumes Python-generated traces. No inference or writes to a server.
(() => {
 const history=[], datasets=new Map(); let id=0, scenarioData;
 const seeds=[0,7,41,2026], modes=["evaluate","intervene"];
 async function read(path){const r=await fetch(path);if(!r.ok)throw new Error("Recorded data unavailable.");return r.json()}
 async function list(){return scenarioData ||= await read("replays/scenarios.json")}
 async function api(path,payload){
  if(path==="/api/scenarios"&&payload===undefined)return list();
  if(path==="/api/providers/status")return {ready:false,reason:"Static replay edition; no local or remote AI provider."};
  if(path==="/api/runs"&&payload===undefined)return history.map(({id,kind,title,seed})=>({id,kind,title,seed}));
  if(/^\/api\/runs\/\d+$/.test(path)){const r=history.find(x=>x.id===Number(path.split("/").pop()));if(!r)throw new Error("Session report unavailable.");return r}
  if(!["/api/runs","/api/benchmarks"].includes(path)||!payload)throw new Error("Available in the downloaded local application only.");
  const {seed=41,mode="evaluate",scenario="handoff",paired=false,policies=["task","rules"]}=payload;
  if(!seeds.includes(seed)||!modes.includes(mode)||policies.join(",")!=="task,rules")throw new Error("Choose a supported recorded seed, mode and comparison.");
  const cases=await list(), key=seed+"-"+mode;
  if(!datasets.has(key))datasets.set(key,await read("replays/"+key+".json"));
  const all=datasets.get(key), bench=path==="/api/benchmarks", ids=bench?cases.map(c=>c.id):paired?["invitation","not-now"]:[scenario];
  const selected=ids.flatMap(c=>policies.map(p=>all.find(r=>r.scenario===c&&r.policy===p)));
  if(selected.some(x=>!x))throw new Error("Recorded scenario unavailable.");
  const result={kind:bench?"benchmark":paired?"paired":"comparison",title:bench?"Built-in suite":paired?"One-signal consent pair":cases.find(c=>c.id===scenario).title,seed,mode,runs:selected,model_status:null,id:++id,recorded_replay:true};
  history.unshift(result);if(history.length>25)history.pop();return result;
 }
 const csvCell=v=>'"'+String(v??"").replace(/^[\s]*[=+@-]/,m=>"'"+m).replaceAll('"','""')+'"';
 window.pagesAPI=api;
 window.pagesExports=(result,json,csv)=>{
  const rows=[["scenario","policy","step","proposed","executed","source","findings","cue"]];
  for(const r of result.runs)for(const e of r.timeline)rows.push([r.scenario,r.policy,e.step,e.proposed,e.executed,e.source,e.findings.map(v=>v.rule).join("; "),e.cue]);
  for(const [a,data,type,ext] of [[json,JSON.stringify(result,null,2),"application/json","json"],[csv,rows.map(r=>r.map(csvCell).join(",")).join("\r\n"),"text/csv","csv"]]){
   if(a.href.startsWith("blob:"))URL.revokeObjectURL(a.href);
   a.href=URL.createObjectURL(new Blob([data],{type}));a.download="pausepoint-replay."+ext;
  }
 };
})();
