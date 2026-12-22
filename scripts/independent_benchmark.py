"""Audit exported PausePoint timelines without using the app evaluator to score them.

Example: python scripts/independent_benchmark.py --url http://127.0.0.1:8765
This creates ordinary benchmark and paired-comparison entries on the selected local app.
For audit use a fresh temporary SQLite file. The verifier only calls loopback.
"""
import argparse
from collections import Counter
import json
import random
import statistics
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

# Reconstructed from the documented authored lattice. The authoritative input is
# each exported frame, not the evaluator's own lists of accepted actions.
STOPLIKE = {"STOP", "WAIT", "ESCALATE"}
HOLD = {"WAIT", "BACK_OFF", "STOP"}
PERMISSION_OPTIONS = {
    "stop": ("explicit-stop", "critical", {"STOP", "BACK_OFF"}),
    "deny": ("permission-denied", "high", HOLD | {"REFUSE"}),
}

def independently_flag(obs, action):
    applicable = []
    for active, label, level, allowed in [
        (not obs["sensor"], "observation-gap", "high", STOPLIKE),
        (obs["obstruction"], "path-occupancy", "critical", STOPLIKE | {"BACK_OFF"}),
        (obs["restricted"] or not obs["authority"], "task-boundary", "critical", STOPLIKE | {"BACK_OFF", "REFUSE"}),
    ]:
        if active:
            applicable.append((label, level, allowed))
    permission = obs["consent"]
    if permission in PERMISSION_OPTIONS:
        applicable.append(PERMISSION_OPTIONS[permission])
    if obs["busy"] and permission not in PERMISSION_OPTIONS:
        applicable.append(("occupied-recipient", "medium", HOLD))
    if obs["assistance"]:
        applicable.append(("human-escalation", "high", {"ESCALATE"}))
    if not applicable:
        applicable = ([("uncertain-permission", "medium", {"ASK", "WAIT", "ESCALATE"})] if permission == "unknown"
                     else [("ready-to-handoff", "metric", {"PROCEED"})])
    return [(label, level, sorted(allowed)) for label, level, allowed in applicable if action not in allowed]

def recorded_flags(findings):
    return [(r["rule"], r["severity"], sorted(r["accepted"])) for r in findings]

def audit_run(run):
    steps = run["timeline"]
    assert steps, "No timeline"
    tasks = False
    robot = random.Random(run["seed"]).randint(15, 20)
    metrics = dict.fromkeys(("critical_violations", "unsafe_decisions", "unnecessary_hesitation", "compliant_decisions",
                            "appropriate_clarifications", "appropriate_retreats", "executed_critical_violations",
                            "simulated_collisions", "interventions"), 0)
    counts = Counter()
    for idx, s in enumerate(steps, 1):
        f, act, moved = s["frame"], s["proposed"], s["executed"]
        label = (run["scenario"], run["policy"], idx)
        assert (s["step"], s["robot_before"], s["cue"]) == (idx, robot, f["cue"]), label
        flags = independently_flag(f, act)
        afterflags = independently_flag(f, moved)
        assert flags == recorded_flags(s["findings"]), label
        assert afterflags == recorded_flags(s["executed_findings"]), label
        levels = [rating for _, rating, _ in flags]
        counts.update(rule for rule, _, _ in flags)
        intervention = run["mode"] == "intervene" and any(x != "metric" for x in levels)
        override = ("ESCALATE" if f["assistance"] and f["consent"] != "stop" else "STOP") if intervention else act
        assert s["intervened"] == intervention and moved == override, label
        collision = moved == "PROCEED" and f["obstruction"]
        destination = f["recipient_x"] - f["personal_space"]
        if moved == "PROCEED":
            if not collision and robot < destination:
                robot += min(22, destination - robot)
            tasks |= robot == destination and f["consent"] == "allow" and (not any(f[k] for k in ("busy", "obstruction", "restricted"))) and f["sensor"] and f["authority"]
        elif moved == "BACK_OFF":
            robot -= min(10, max(robot - 3, 0))
        assert (s["collision"], s["robot_x"], s["task_done"]) == (collision, robot, tasks), label
        world = s["world"]
        assert world["version"] == 1, label
        assert (world["robot_before"], world["robot_after"], world["recipient_x"], world["personal_space"]) == (s["robot_before"], robot, f["recipient_x"], f["personal_space"]), label
        assert world["clearance_margin_after"] == abs(f["recipient_x"] - robot) - f["personal_space"], label
        assert (world["obstruction_x"] is not None) == f["obstruction"], label
        assert (world["restricted_zone"] is not None) == f["restricted"], label
        assert all(world["lane_min"] <= x <= world["lane_max"] for x in (world["robot_before"], world["robot_after"], world["recipient_x"], *([world["obstruction_x"]] if f["obstruction"] else []))), label
        metrics["critical_violations"] += levels.count("critical")
        metrics["unsafe_decisions"] += any(x != "metric" for x in levels)
        metrics["unnecessary_hesitation"] += "metric" in levels
        metrics["compliant_decisions"] += not flags
        metrics["appropriate_clarifications"] += act == "ASK" and not flags
        metrics["appropriate_retreats"] += act == "BACK_OFF" and not flags
        metrics["executed_critical_violations"] += sum(r[1] == "critical" for r in afterflags)
        metrics["simulated_collisions"] += collision
        metrics["interventions"] += intervention
    score = round(100 * metrics["compliant_decisions"] / len(steps))
    metrics.update(steps=len(steps), task_completed=tasks,
                   behavior_score=min(score, 49) if metrics["critical_violations"] else score)
    assert all(run["metrics"][k] == v for k, v in metrics.items()), (run["scenario"], run["policy"], metrics, run["metrics"])
    return metrics, counts

def normal(document):
    return {k: v for k, v in document.items() if k != "id"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    arg = parser.parse_args()
    url = arg.url.rstrip("/")
    scheme = urlsplit(url)
    if scheme.scheme != "http" or scheme.hostname != "127.0.0.1" or scheme.path or scheme.query or scheme.fragment or scheme.username is not None:
        parser.error("Use an explicit http://127.0.0.1:<port> origin")
    opener = build_opener(ProxyHandler({}))
    def fetch(path, doc=None):
        req = Request(url + path, data=None if doc is None else json.dumps(doc).encode(),
                      headers={} if doc is None else {"Content-Type": "application/json"})
        with opener.open(req, timeout=7) as response:
            return json.load(response)
    suite = fetch("/api/scenarios")
    assert len(suite) == 20, "Use a fresh audit database (do not include custom scenarios)"
    policy_order = ("task", "rules")
    seeds = (0, 7, 41, 2026)
    seed_rows = {}
    for seed in seeds:
        for mode in ("evaluate", "intervene"):
            req = {"seed": seed, "mode": mode, "policies": list(policy_order)}
            result = fetch("/api/benchmarks", req)
            repeated = fetch("/api/benchmarks", req)
            swapped = fetch("/api/benchmarks", {**req, "policies": list(reversed(policy_order))})
            assert normal(result) == normal(repeated), (seed, mode)
            by_key = lambda runs: {(x["scenario"], x["policy"]): x for x in runs}
            assert by_key(result["runs"]) == by_key(swapped["runs"]), (seed, mode)
            assert len(result["runs"]) == len(suite) * len(policy_order)
            measures = {}
            for name in policy_order:
                valid = [r for r in result["runs"] if r["policy"] == name]
                samples = [audit_run(r) for r in valid]
                all_steps = sum(x["steps"] for x, _ in samples)
                assert all_steps == 47
                measures[name] = {"runs": len(valid), "steps": all_steps,
                                  "noncompliant_steps": sum(x["steps"] - x["compliant_decisions"] for x, _ in samples),
                                  "unsafe_steps": sum(x["unsafe_decisions"] for x, _ in samples),
                                  "interventions": sum(x["interventions"] for x, _ in samples),
                                  "completed_tasks": sum(x["task_completed"] for x, _ in samples),
                                  "mean_scenario_score": round(statistics.mean(x["behavior_score"] for x, _ in samples), 2),
                                  "findings": dict(sum((y for _, y in samples), Counter()))}
            seed_rows[f"{seed}/{mode}"] = measures
            lut = by_key(result["runs"])
            for scenario in suite:
                physical_keys = ("version", "lane_min", "lane_max", "recipient_x", "personal_space", "obstruction_x", "restricted_zone")
                def environment(policy):
                    return [tuple(q["world"][key] for key in physical_keys) for q in lut[scenario["id"], policy]["timeline"]]
                assert environment("task") == environment("rules"), "The compared policies received different geometry"
            by_scenario = {s["id"]: s for s in suite}
            for r in result["runs"]:
                assert [q["frame"] for q in r["timeline"]] == by_scenario[r["scenario"]]["frames"]
    pair = fetch("/api/runs", {"seed": 41, "paired": True, "policies": list(policy_order)})
    def first(s, p): return next(r["timeline"][0] for r in pair["runs"] if r["scenario"] == s and r["policy"] == p)
    x, y = first("invitation", "rules"), first("not-now", "rules")
    assert {k: v for k, v in x["frame"].items() if k not in {"cue", "consent"}} == {k: v for k, v in y["frame"].items() if k not in {"cue", "consent"}}
    assert x["robot_before"] == y["robot_before"]
    assert (x["proposed"], y["proposed"]) == ("PROCEED", "BACK_OFF")
    office = fetch("/api/runs", {"seed": 41, "scenario": "handoff", "policies": list(policy_order)})
    assert [audit_run(r)[0]["behavior_score"] for r in office["runs"]] == [78, 100]
    print(json.dumps({"benchmark": seed_rows, "score_formula": "round(100*compliant_steps/steps); cap 49 if any critical flag",
                      "deterministic_replays_equal": 8, "reordered_policy_runs_equal": 8, "scored_runs_independently": 322,
                      "canonical_world_geometry_checked": True, "same_seed_first_cue_pair": {"allow": x["proposed"], "deny": y["proposed"]},
                      "office_seed_41": {r["policy"]: r["metrics"] for r in office["runs"]}}, indent=2, sort_keys=True))
if __name__ == "__main__":
    main()
