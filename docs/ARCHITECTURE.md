# PausePoint architecture

```mermaid
flowchart LR
    UI["Browser workbench · WebGL / SVG fallback"]
    API["Local Python JSON API"]
    CASE["Seed + scripted scenario"]
    OBS["Simulated observations"]
    POLICY["Candidate policy · task-first / rule-aware / local model"]
    PROPOSED["Proposed action"]
    RULES["Independent evaluator · authored labels and rules"]
    MODE["Evaluate / simulated intervention"]
    MOTION["Execute bounded simulated action"]
    TRACE["Trace · proposal, execution, findings, metrics"]
    DB[("Local SQLite")]
    UI -->|"scenario / policy / seed / mode"| API
    API --> CASE
    CASE --> OBS
    OBS --> POLICY
    POLICY --> PROPOSED
    CASE -->|"authored labels not passed to the model"| RULES
    PROPOSED --> RULES
    PROPOSED --> MODE
    RULES --> MODE
    MODE --> MOTION
    PROPOSED --> TRACE
    RULES --> TRACE
    MOTION --> TRACE
    TRACE --> DB
    DB -->|"replay / JSON / CSV"| UI
```

1. **Input and state.** The local API validates the scenario, seed, policy selection and operating mode. The seed determines the initial lane position. A case supplies scripted cues and state changes such as path occupancy, explicit permission and task boundaries. These are inputs, not inferred human states.
2. **Proposal.** The selected policy proposes one action from the fixed vocabulary. The optional local language model sees the utterance and select structured observations, not internal labels, accepted-action lists or severity. The loopback provider adapts and validates structured output within a bounded request budget. It cannot invoke tools. Invalid, unavailable or over-budget inference is recorded as a Rule-aware fallback rather than an AI run. The generated rationale is advisory and unverified.
3. **Independent evaluation.** The rule evaluator checks the original proposal. Evaluate mode records the findings; intervention mode can substitute STOP or ESCALATE within the simulator. Both the original and executed action are logged and evaluated, so blocking a proposal does not hide it. The movement lane models a limited set of outcomes, not real collision physics.
4. **Trace and presentation.** A run records input versions, seed, actions, source attribution, applicable findings and evidence. SQLite stores run history and custom scenarios. WebGL and the SVG fallback replay recorded simulation data; neither changes the score. Export JSON for the full trace or CSV for the individual decision rows. See [reproduction steps](REPRODUCIBILITY.md) and [related work](RELATED-WORK.md).

The application is a loopback-only research prototype. It does not control devices, observe real people, certify policies or provide a public deployment surface.

For a shareable vector version, see [architecture diagram](ARCHITECTURE.svg).
