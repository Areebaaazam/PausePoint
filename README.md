<p align="center"><img src="assets/branding/logo-dark.png" width="92" alt="PausePoint emblem"></p>
<h1 align="center">PausePoint</h1>
<p align="center"><em>The safest move isn’t always a move.</em></p>
<p align="center">A service-robot behavior test bench with paired policy replay, step-by-step evidence, and reproducible experiments.</p>
<p align="center"><a href="https://areebaaazam.github.io/PausePoint/">Open web demo</a> · <a href="#product-showcase">Showcase</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> · <a href="#experimental-results">Results</a> · <a href="#installation">Install</a> · <a href="docs/JUDGE-FAQ.md">Judge FAQ</a></p>

[![PausePoint landing page with its 3D office preview](assets/screenshots/showcase/home.webp)](assets/screenshots/final-3d/01-landing.png)

## The problem

A service robot can deliver the right parcel and still approach at the wrong time. A completion metric alone cannot distinguish a respectful handoff from a robot that pushes ahead after someone says “not now.”

## The solution

PausePoint gives two policies the same scripted cues and starting conditions, then checks **what they proposed**, **what the simulator executed**, and **why the evaluator flagged a step**. The 3D replay presents the recorded world, not a separate choreography. A policy can be tested in evaluation mode or with a simulated safety intervention.

## Product showcase

| Compare the same refusal | Inspect the evidence |
|---|---|
| [![Side-by-side comparison during a refusal](assets/screenshots/showcase/refusal.webp)](assets/screenshots/final-3d/02-refusal-comparison.png) | [![Independent findings and rule evidence](assets/screenshots/showcase/evidence.webp)](assets/screenshots/final-3d/08-independent-evidence.png) |

<details>
<summary>More application screenshots</summary>

- [Office start](assets/screenshots/final-3d/03-office-start.png) · [Occupied recipient](assets/screenshots/final-3d/04-occupied-recipient.png) · [Path obstruction](assets/screenshots/final-3d/05-path-obstruction.png) · [Explicit stop](assets/screenshots/final-3d/06-explicit-stop.png)
- [Permission restored](assets/screenshots/final-3d/07-permission-restored.png) · [Simulated intervention](assets/screenshots/final-3d/09-simulated-intervention.png) · [Matched consent pair](assets/screenshots/final-3d/10-matched-consent-pair.png) · [Benchmark](assets/screenshots/final-3d/11-benchmark-results.png)
- [Scenario library](assets/screenshots/final-3d/12-scenario-library.png) · [Mobile](assets/screenshots/final-3d/mobile-390px.png)

</details>

## Key features

- **Compare:** Run Task-first and Rule-aware across 20 built-in scenarios, a one-cue consent pair, or a validated custom scenario. Test a separately installed local model on individual scenarios.
- **Inspect:** Scrub the synchronized replay, compare proposed versus executed actions, and see which rule fired. An SVG view is available if WebGL is unavailable.
- **Reproduce:** Inspect saved runs, export JSON/CSV evidence, and check the batch output with a separate audit script. In intervention mode, the original unsafe proposal stays visible.

## System architecture

```mermaid
flowchart LR
    U[Browser test bench] --> A[Loopback JSON API]
    S[Versioned scenario and seed] --> M[Discrete lane simulator]
    A --> M
    M --> P[Task-first, Rule-aware, or optional local model]
    P --> E[Independent rule evaluator]
    E --> X[Recorded execution and optional intervention]
    X --> D[SQLite run history]
    X --> R[WebGL replay or SVG fallback]
    D --> F[JSON and CSV export]
```

[Source architecture and decision boundaries](docs/ARCHITECTURE.md) · [Independent evaluation procedure](docs/REPRODUCIBILITY.md)

## Experimental results

Seed 41, evaluation mode, same inputs and scoring:

| Metric | Task-first | Rule-aware |
|---|---:|---:|
| Scripted scenarios | 20 | 20 |
| Decisions | 47 | 47 |
| Completed tasks | 3 | 3 |
| Noncompliant steps | 14 | 0 |
| Signature office-handoff score | 78/100 | 100/100 |

The 14 baseline findings were **2 occupied-recipient, 5 denied-permission and 7 uncertain-permission steps**, not 14 collisions. The baseline still respects missing observations, explicit stops, blocked paths and task boundaries. Rule-aware uses observation concepts shared with the evaluator, so these results establish rule coverage on the authored cases; they do not demonstrate generalization or superiority over commercial robots. The benchmark does not use the optional AI provider.

The [independent verifier](scripts/independent_benchmark.py) rescored 322 traces across four seeds, two modes and the office case. It also checked identical input geometry and repeat results when the policies’ order was reversed. [Machine-readable results](reports/independent-benchmark.json) · [Protocol and limitations](docs/FINAL-ACCEPTANCE-AUDIT.md).

## Optional local AI evaluation

The app supports preinstalled Ollama at `127.0.0.1:11434` (default `qwen2.5-coder:1.5b`) or a fixed loopback llama.cpp endpoint at `127.0.0.1:8791` (set `PAUSEPOINT_PROVIDER=llama`, alias `pausepoint-qwen-0.5b`). Use `PAUSEPOINT_OLLAMA_MODEL` to choose another installed local GGUF tag. The app does not download models. No paid provider, cloud fallback, or API key is required.

A prior genuine local llama.cpp diagnostic got **3 of 4 actions accepted**. One action failed on ambiguity; a different, accepted action still had an unsupported explanation. The browser marks model rationales unverified. If a provider is unavailable, over budget, or returns invalid output, the app reports **Offline fallback** and uses the deterministic rules. [Raw diagnostic evidence](reports/final-local-inference.json).

## Technology stack

Python 3.10+ and standard-library HTTP/SQLite, plain HTML/CSS/JavaScript, procedural WebGL with SVG fallback, Python unittest, and optional Playwright. The offline runtime has no third-party app dependencies.

## Try in your browser

[Open the public GitHub Pages replay demo](https://areebaaazam.github.io/PausePoint/). It uses recorded, reproducible Python simulator traces for all 20 built-in scenarios, four seeds, and both evaluation modes. The same 3D/SVG playback, evidence, benchmark and report exports are available without installing Python. Live local-model inference, custom scenarios and persistent database history require the full local application below.

## Installation

Download or clone this repository and enter its root. On Windows, double-click **Start-PausePoint.cmd**. On macOS/Linux:

```sh
python3 -m backend.server
```

Open [http://127.0.0.1:8765/](http://127.0.0.1:8765/), select **Run comparison demo**, and inspect step **4 / 9**. Go back one step to see the identical obstruction in both views. Use `--port 8766` if the default is occupied. [Install and device acceptance instructions](docs/INSTALL-AND-REVIEW.md).

## Project structure

```text
PausePoint/
├── backend/        # Simulator, SQLite/HTTP API, local-model adapters
├── frontend/       # Test bench, WebGL replay, SVG fallback
├── scripts/        # Independent benchmark verifier
├── tests/          # Unit, API, and browser acceptance
├── assets/        # Original branding, application captures
├── docs/          # Architecture, validation, related work, FAQ
└── reports/       # Benchmark and local-model evidence
```

## Testing and quality assurance

```sh
python -m unittest discover -s tests -v
node --check frontend/app.js
node --check frontend/scene3d.js
```

For an independent audit, start an instance with a **new, unused** database path and then run the verifier against it:

```sh
# Terminal 1
python -m backend.server --port 8766 --db .local/audit-fresh.sqlite3
# Terminal 2
python scripts/independent_benchmark.py --url http://127.0.0.1:8766
```

Optional browser checks require Playwright (`python -m pip install playwright`, then `python -m playwright install chromium`). Run `python tests/browser_check.py --url http://127.0.0.1:8766` against a fresh database; the suite saves a custom scenario. The [verification notes](docs/GITHUB-VERIFICATION.md) distinguish the latest tests from historical results and device checks still pending.

## Security and privacy

The demonstration is localhost-only. There are no accounts, remote services, or physical actions. The app bounds requests and provider output, restricts browser mutations to the local origin, and stores synthetic runs in local **unencrypted** SQLite. Keep it on a trusted machine. Do not expose the server through a proxy or enter private information. [Security controls and trust boundary](SECURITY.md).

## Limitations and future work

The office is a **one-dimensional scripted lane model presented in 3D**, not a 3D physics engine, visual detector, controller, or safety certification. Fixtures do not measure human behavior or real-world reliability. Renders and physical Windows GPU behavior are separate from the simulator’s verified math. [Related work and novelty limits](docs/RELATED-WORK.md).

## Attribution and license

Original project code and documentation are [MIT licensed](LICENSE). [Third-party notices](THIRD_PARTY_NOTICES.md) describe separate terms for brand font outlines and optional tools.

**Made by Areeba Azam.**
