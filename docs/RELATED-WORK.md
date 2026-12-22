# Evaluation context and related work

PausePoint is a simulation-based research prototype, not a robot controller, safety certification, or measure of human comfort. Its contribution is a focused diagnostic: control the scenario, alter one consent cue, and inspect whether the proposed action still fits the changed situation.

| Existing work | What it measures or provides | How PausePoint’s scope differs |
|---|---|---|
| [SocNavBench, Biswas et al.](https://arxiv.org/abs/2103.00047) | Grounded simulation scenarios drawn from real pedestrian trajectories, plus metrics for comparing social navigation algorithms. | PausePoint trades realism and navigation breadth for scripted, event-level inspection of decisions such as when to wait or ask. |
| [SocNavGym, Kapoor et al.](https://arxiv.org/abs/2304.14102) | Configurable social-navigation simulation, rewards and metrics for training and evaluating navigation agents. | PausePoint compares action proposals and grades them separately. It is not a reinforcement-learning training environment. |
| [Principles and Guidelines for Evaluating Social Robot Navigation Algorithms, Francis et al.](https://dspace.mit.edu/entities/publication/64188355-79c5-4652-8d4e-d6e8f2b98e1b) | Defines social-navigation principles including safety, comfort and responsiveness to context, and gives guidance for metrics and benchmarks. | The prototype runs a small, explicitly labeled set of context-sensitive checks; it does not claim to implement the full framework. |
| [A Protocol for Validating Social Navigation Policies](https://research.google/pubs/a-protocol-for-validating-social-navigation-policies/) | Uses canonical social navigation scenarios and in-situ questionnaires for comparable human evaluation. | PausePoint can identify candidate regressions before a human validation study. It does not collect human ratings or validate perceived comfort. |
| [IntSense](https://intsense.ai/) | Applies and benchmarks a physical-robot interaction policy layer, including when to approach, wait or disengage. | PausePoint tests pre-deployment candidate decisions in scripted replays. There is no integration, performance comparison or endorsement. |

The built-in consent pair holds the later cue sequence, geometry and start seed fixed. The first cue and its matching internal consent label switch between invitation and refusal. Compare the proposed actions, count incorrect action and needless inaction separately, and keep the original finding when an optional simulated supervisor prevents the action.

The labels describe the authored scenario, not inferred emotions, and multiple answers can be appropriate. The present labels and built-in rules are independently applied but were not independently human-annotated. Stronger validation would reserve held-out scenarios and paraphrases, include irrelevant-cue controls, measure agreement among reviewers, and collect consented human responses before making real-world claims.
