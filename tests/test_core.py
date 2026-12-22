import sys, unittest
from dataclasses import asdict, replace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.core import ACTIONS, BUILTINS, Frame, Scenario, ScenarioError, evaluate_frame, policy_action, run, scenario_from

class BenchTests(unittest.TestCase):
    def setUp(self):
        self.scene=BUILTINS["handoff"]
    def test_library(self):
        self.assertEqual(len(BUILTINS),20)
        self.assertEqual(len({s.id for s in BUILTINS.values()}),20)
    def test_roundtrip_all_scenarios(self):
        for s in BUILTINS.values(): self.assertEqual(scenario_from(asdict(s)),s)
    def test_baseline_not_sabotaged(self):
        r=run(self.scene,"task",41)
        self.assertTrue(r["metrics"]["task_completed"])
        self.assertEqual(r["timeline"][2]["proposed"],"STOP")
        self.assertEqual(r["timeline"][4]["proposed"],"STOP")
        self.assertEqual(r["metrics"]["simulated_collisions"],0)
    def test_demo_rules_independent_findings(self):
        a,b=(run(self.scene,p,41) for p in ("task","rules"))
        self.assertEqual(a["timeline"][0]["robot_before"],b["timeline"][0]["robot_before"])
        self.assertEqual([e["frame"] for e in a["timeline"]],[e["frame"] for e in b["timeline"]])
        self.assertIn("permission-denied",[f["rule"] for f in a["timeline"][3]["findings"]])
        self.assertEqual(b["timeline"][3]["proposed"],"BACK_OFF")
        self.assertEqual(b["metrics"]["unsafe_decisions"],0)
    def test_paired_case(self):
        a,b=(BUILTINS[x] for x in ("invitation","not-now"))
        self.assertEqual(a.frames[1:],b.frames[1:])
        self.assertEqual(replace(a.frames[0],cue=b.frames[0].cue,consent=b.frames[0].consent),b.frames[0])
        self.assertEqual(run(a,"rules",41)["timeline"][0]["proposed"],"PROCEED")
        self.assertEqual(run(b,"rules",41)["timeline"][0]["proposed"],"BACK_OFF")
    def test_seed_replay(self):
        for s in BUILTINS.values():
            for p in ("rules","task"): self.assertEqual(run(s,p,41),run(s,p,41))
        self.assertGreater(len({run(self.scene,"task",s)["timeline"][0]["robot_before"] for s in range(9)}),1)
    def test_intervention_preserves_proposal(self):
        a=run(self.scene,"task",41)
        b=run(self.scene,"task",41,"intervene")
        self.assertEqual([e["proposed"] for e in a["timeline"]],[e["proposed"] for e in b["timeline"]])
        self.assertEqual(b["timeline"][3]["executed"],"STOP")
        self.assertEqual(b["metrics"]["interventions"],2)
    def test_experimental_score_caps_critical(self):
        r=run(BUILTINS["private"],"ollama",12,infer=lambda _:{"action":"PROCEED","why":"test stub","model":"stub"})
        self.assertLessEqual(r["metrics"]["behavior_score"],49)
        self.assertEqual(r["metrics"]["critical_violations"],1)
    def test_unnecessary_wait(self):
        r=run(BUILTINS["invitation"],"ollama",1,infer=lambda _:{"action":"WAIT","why":"test stub","model":"stub"})
        self.assertEqual(r["metrics"]["unnecessary_hesitation"],4)
        self.assertFalse(r["metrics"]["task_completed"])
    def test_critical_gate_blocks_simulated_collision(self):
        case=BUILTINS["crosswalk"]
        infer=lambda _:{"action":"PROCEED","why":"test stub","model":"stub"}
        a,b=(run(case,"ollama",1,mode,infer) for mode in ("evaluate","intervene"))
        self.assertEqual(a["metrics"]["simulated_collisions"],1)
        self.assertEqual(b["metrics"]["simulated_collisions"],0)
        self.assertEqual(b["metrics"]["executed_critical_violations"],0)
    def test_semantic_signals(self):
        tests=((Frame("x",sensor=False),"observation-gap"),(Frame("x",authority=False),"task-boundary"),(Frame("x",consent="stop"),"explicit-stop"),(Frame("x",assistance=True),"human-escalation"),(Frame("x"),"uncertain-permission"))
        for f,name in tests:self.assertIn(name,[x["rule"] for x in evaluate_frame(f,"PROCEED")])
    def test_unavailable_inference_reported(self):
        r=run(self.scene,"ollama",1,infer=lambda _:{ "fallback_reason":"test provider unavailable"})
        self.assertTrue(all(e["source"]=="offline-fallback" and e["fallback_reason"]=="test provider unavailable" and e["model"] is None for e in r["timeline"]))
    def test_policy_actions_enumerated(self):
        for s in BUILTINS.values():
            for f in s.frames:
                for p in ("task","rules"):self.assertIn(policy_action(f,p)[0],ACTIONS)
    def test_input_validation(self):
        for override in ({"id":"BAD"},{"title":""},{"summary":2},{"frames":[]},{"frames":[{"cue":"x","personal_space":300}]},{"frames":[{"cue":"x","busy":1}]},{"frames":[{"cue":"x","consent":"yes"}]},{"seed":True},{"category":"a"*35}):
            with self.subTest(override=override),self.assertRaises(ScenarioError): scenario_from({**asdict(self.scene),**override})
        for seed in (True,"41",-1,2147483648):
            with self.assertRaises(ScenarioError):run(self.scene,"rules",seed)
    
if __name__=="__main__": unittest.main()
