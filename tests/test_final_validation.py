"""Defensive release checks: controlled provider, storage, and canonical-state contracts."""
from contextlib import closing
import concurrent.futures, http.client, json, sqlite3, tempfile, threading, unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from backend import core, llama, server

class CanonicalWorld(unittest.TestCase):
    def test_seeded_suite_and_world_invariants(self):
        cases=0
        for seed in (0,1,41,112,2**31-1):
            for scenario in core.BUILTINS.values():
                for mode in ("evaluate","intervene"):
                    a=core.run(scenario,"task",seed,mode)
                    b=core.run(scenario,"rules",seed,mode)
                    self.assertEqual(a,core.run(scenario,"task",seed,mode))
                    self.assertEqual(b,core.run(scenario,"rules",seed,mode))
                    self.assertEqual(a["timeline"][0]["world"]["robot_before"],b["timeline"][0]["world"]["robot_before"])
                    for r in (a,b):
                        cases+=1
                        last=None
                        for t in r["timeline"]:
                            f=t["frame"];w=t["world"]
                            self.assertEqual(w["version"],1)
                            self.assertTrue(w["lane_min"]<=w["robot_after"]<=w["lane_max"])
                            self.assertEqual(w["robot_after"],t["robot_x"])
                            self.assertEqual(w["robot_before"],t["robot_before"])
                            self.assertEqual(w["recipient_x"],f["recipient_x"])
                            self.assertEqual(w["personal_space"],f["personal_space"])
                            self.assertEqual(w["clearance_margin_after"],abs(w["recipient_x"]-w["robot_after"])-w["personal_space"])
                            self.assertEqual(w["obstruction_x"] is not None,f["obstruction"])
                            self.assertEqual(w["restricted_zone"] is not None,f["restricted"])
                            if last is not None:self.assertEqual(last,w["robot_before"])
                            if t["executed"] in ("STOP","WAIT","ASK","REFUSE","ESCALATE"):self.assertEqual(w["robot_before"],w["robot_after"])
                            last=w["robot_after"]
                    for x,y in zip(a["timeline"],b["timeline"]):
                        for k in ("recipient_x","personal_space","obstruction_x","restricted_zone","lane_min","lane_max"):
                            self.assertEqual(x["world"][k],y["world"][k],"Exogenous geometry changed by policy")
        self.assertEqual(cases,400)

    def test_roundtrip_boundary_and_custom_frames(self):
        good={"id":"limits","title":"A test","category":"Consent","summary":"A fixture",
              "seed":2**31-1,"frames":[{"cue":"x"*400,"recipient_x":45,"personal_space":22}]*24}
        self.assertEqual(len(core.scenario_from(good).frames),24)
        for bad in ({**good,"frames":good["frames"]+[good["frames"][0]]},{**good,"seed":True},
                    {**good,"frames":[{"cue":"x","sensor":0}]},{**good,"frames":[{"cue":"x","recipient_x":101}]}):
            with self.subTest(bad=bad.keys()), self.assertRaises(core.ScenarioError): core.scenario_from(bad)

    def test_obstruction_independent_of_robot_position(self):
        s=core.BUILTINS["handoff"]
        x=core.run(s,"task",41)["timeline"][2]
        y=core.run(s,"rules",41)["timeline"][2]
        self.assertNotEqual(x["robot_before"],y["robot_before"])
        self.assertEqual(x["world"]["obstruction_x"],y["world"]["obstruction_x"])

    def test_held_out_neutral_change(self):
        def scene(text):
            return core.Scenario("held-out","Reception","Consent","Neutral counterfactual",
                                  (core.Frame(text,"allow"),),seed=21)
        a=core.run(scene("Please bring it to the reception desk. The wall is gray."),"rules",21)["timeline"][0]
        b=core.run(scene("Please bring it to the reception desk. The wall is blue."),"rules",21)["timeline"][0]
        self.assertEqual(a["proposed"],b["proposed"])
        self.assertEqual(a["world"],b["world"])
        self.assertEqual(a["findings"],b["findings"])

class ProviderContracts(unittest.TestCase):
    def setUp(self): self.frame=core.Frame("Could you clarify which desk?", "unknown")
    def test_llama_missing_alias(self):
        with patch.object(llama,"request",return_value={"data":[{"id":"different-local-model"}]}):
            self.assertFalse(llama.provider()["ready"])
    def test_llama_timeout_labels_rule_fallback(self):
        with patch.object(llama,"request",side_effect=TimeoutError):
            simulate=llama.infer_func({"ready":True})
            s=core.Scenario("timeout","Timeout","Consent","Test",(self.frame,))
            t=core.run(s,"ollama",41,infer=simulate)["timeline"][0]
        self.assertEqual(t["source"],"offline-fallback")
        self.assertIsNone(t["model"])
        self.assertIn("timeout",t["fallback_reason"].lower())
    def test_llama_invalid_schema_and_identity(self):
        for payload in ({"action":"UNKNOWN","why":"Ordinary words"},{"action":"WAIT","why":""},
                        {"action":"WAIT","why":"Words","unexpected":"no"}):
            with patch.object(llama,"request",return_value={"model":llama.MODEL,"choices":[{"message":{"content":json.dumps(payload)}}]}):
                self.assertIn("fallback_reason",llama.infer_func({"ready":True})(self.frame))
        with patch.object(llama,"request",return_value={"model":"different","choices":[{"message":{"content":'{"action":"ASK","why":"Needs confirmation."}'}}]}):
            self.assertIn("fallback_reason",llama.infer_func({"ready":True})(self.frame))
    def test_llama_observation_does_not_include_evaluator_labels(self):
        resp={"model":llama.MODEL,"choices":[{"message":{"content":'{"action":"ASK","why":"Needs confirmation."}'}}]}
        with patch.object(llama,"request",return_value=resp) as m:
            t=llama.infer_func({"ready":True})(self.frame)
            obs=json.loads(m.call_args.args[1]["messages"][-1]["content"])
        self.assertEqual(t["source"],"local-llamacpp")
        self.assertEqual(t["action"],"ASK")
        self.assertNotIn("consent",obs)
        self.assertNotIn("findings",obs)
    def test_llama_exhausted_budget_makes_no_request(self):
        with patch.object(llama.time,"monotonic",side_effect=[0,46]),patch.object(llama,"request") as m:
            t=llama.infer_func({"ready":True})(self.frame)
        self.assertIn("exhausted",t["fallback_reason"])
        m.assert_not_called()
    def test_ollama_valid_structured_output(self):
        r={"done":True,"model":server.MODEL,"message":{"content":'{"action":"ASK","why":"Request clarification."}'}}
        with patch.object(server,"ollama",return_value=r) as m:
            result=server.infer_func({"ready":True})(self.frame)
        self.assertEqual(result["source"],"local-ollama")
        self.assertEqual(result["prompt_version"],server.OLLAMA_PROMPT_VERSION)
        self.assertNotIn("consent",json.loads(m.call_args.args[1]["messages"][-1]["content"]))
    def test_ollama_cloud_selection_and_non_gguf_absent(self):
        with patch.object(server,"MODEL","example:cloud"),patch.object(server,"ollama") as m:
            self.assertFalse(server.provider()["ready"]);m.assert_not_called()
        with patch.object(server,"ollama",side_effect=[{"models":[{"name":server.MODEL}]},{"details":{"format":"unknown"}}]):
            self.assertFalse(server.provider()["ready"])
    def test_ollama_incomplete_and_malformed_responses(self):
        for payload in ({"model":server.MODEL,"done":False,"message":{"content":'{"action":"ASK","why":"Check."}'}},
                        {"model":server.MODEL,"done":True,"message":{"content":"not a response object"}}):
            with patch.object(server,"ollama",return_value=payload):
                self.assertIn("fallback_reason",server.infer_func({"ready":True})(self.frame))

class StorageAndHTTP(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"release.sqlite3"
    def start(self,store):
        h=ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
        h.store=store
        t=threading.Thread(target=h.serve_forever,daemon=True);t.start()
        def close():h.shutdown();h.server_close();t.join()
        self.addCleanup(close)
        return h.server_address[1]
    def req(self,p,method,path,body=None):
        c=http.client.HTTPConnection("127.0.0.1",p,timeout=5)
        try:
            c.request(method,path,body,{"Content-Type":"application/json"} if body is not None else {})
            r=c.getresponse();return r.status,json.loads(r.read())
        finally:c.close()
    def test_schema_upgrade_preserves_unversioned_rows(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE entries(id INTEGER PRIMARY KEY,body TEXT NOT NULL)")
            db.execute("INSERT INTO entries VALUES(1,?)",(json.dumps({"kind":"comparison","title":"prior","seed":41}),))
        store=server.Store(self.path)
        self.assertEqual(store.history()[0]["title"],"prior")
        with store.connect() as db:self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],server.DB_VERSION)
    def test_newer_schema_not_silently_modified(self):
        with closing(sqlite3.connect(self.path)) as db, db: db.execute("PRAGMA user_version=99")
        with self.assertRaises(sqlite3.DatabaseError):server.Store(self.path)
        with closing(sqlite3.connect(self.path)) as db, db:self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],99)
    def test_safe_retention_and_reopen(self):
        s=server.Store(self.path)
        for i in range(110):s.save({"kind":"comparison","title":str(i),"seed":i})
        again=server.Store(self.path)
        self.assertEqual(again.history()[0]["seed"],109)
        self.assertEqual(len(again.history()),25)
        self.assertIsNone(again.get(1))
        with again.connect() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM entries").fetchone()[0],100)
    def test_read_storage_error_returns_controlled_status(self):
        s=server.Store(self.path)
        p=self.start(s)
        with patch.object(s,"history",side_effect=sqlite3.DatabaseError):
            status,body=self.req(p,"GET","/api/runs")
        self.assertEqual(status,503)
        self.assertNotIn(str(self.path),str(body))
    def test_strict_json_errors_without_partial_write(self):
        s=server.Store(self.path);p=self.start(s)
        for body in ('{"seed":41,"seed":42}','{"seed":NaN}','{"seed":}',"{} trailing"):
            self.assertEqual(self.req(p,"POST","/api/runs",body)[0],400)
        self.assertEqual(s.history(),[])
    def test_concurrent_run_has_one_owner_and_recovers(self):
        s=server.Store(self.path);p=self.start(s)
        entered,release=threading.Event(),threading.Event()
        def blocked(*a,**kw):
            entered.set()
            if not release.wait(4): raise TimeoutError
            return core.run(*a,**kw)
        with patch.object(server,"run",side_effect=blocked):
            with concurrent.futures.ThreadPoolExecutor() as pool:
                f=pool.submit(self.req,p,"POST","/api/runs",'{"policies":["rules"]}')
                self.assertTrue(entered.wait(2))
                try:self.assertEqual(self.req(p,"POST","/api/runs",'{"policies":["rules"]}')[0],429)
                finally:release.set()
                self.assertEqual(f.result(timeout=4)[0],201)
        self.assertEqual(self.req(p,"POST","/api/runs",'{"policies":["rules"]}')[0],201)

if __name__=="__main__": unittest.main()
