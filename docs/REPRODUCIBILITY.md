# Reproduce a PausePoint evaluation

Use the Test Bench to choose a case, supported policies, seed and mode. Start with seed 41, Office handoff, Task-first vs Rule-aware, Evaluate only. Move to step 4: Task-first proposes PROCEED and the independent evaluator identifies permission-denied; Rule-aware proposes BACK_OFF. Load the same settings in Intervention mode: the former proposal remains PROCEED but its simulator action becomes STOP. After consent changes, both policies can finish the handoff. Export the actual record to JSON or CSV.

An immutable result consists of rounded deterministic motion, sequenced synthetic cues, proposed/executed audit streams, evaluator findings, and explicit source labels. Case choice, seed, versions, provider and model metadata appear in JSON. Policy comparisons share scenario conditions and seeded start; what each policy actually did after those cues can differ. Custom cases are validated and persisted; version built-in cases independently before changing evaluation baselines.

The two consent pair fixtures share geometry, seed and later cues and differ only by the first consent label and its utterance. Report low override and low incorrect hesitation together rather than optimizing a single score. The verifier evaluates the proposed path even if the demonstrator chooses to intervene.

The inference layer receives the cue and synthetic observations, not the evaluator finding, accepted action sets, severity labels or internal consent annotation. It cannot run code or modify a project. Full robot navigation, cyber-physical verification, robust inference over real sensor feeds, and generalized consent claims are out of scope.
