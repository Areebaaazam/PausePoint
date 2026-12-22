# GitHub candidate verification

The source here was prepared from the final review archive, source revision `10f17da17c9e153caf866c17d141339c104fb50c`. This pass updates documentation, prepares repository-friendly screenshots, expands the browser test to observe mobile page errors and requests, and adds automated checks. It does not change application scoring, policies, motion, or the renderer.

## Re-run for this candidate

- **38 tests passed** on Python 3.12.16 (Linux), covering simulator rules, HTTP validation and rejection paths, provider failure paths, exports, storage, and recorded world geometry.
- Both application JavaScript files passed syntax checks with Node.js 24.24.0.
- The independent verifier queried a fresh, running loopback app and rescored **322 traces**; eight deterministic repeated batches and eight policy reorder checks agreed. The result matched the previous audit. Seed 41 reproduced 14 vs 0 noncompliant steps, 47 decisions per policy, and 3 completed tasks per policy.
- All **20 PNG/WebP assets** in the GitHub source package decoded; all **7 SVGs** parsed. The 12 desktop source screenshots are native 3840×2160 captures; the README previews are smaller WebP copies.
- A fresh browser rerun was attempted. The initially named Chromium launcher did not have a browser executable behind it, and the separate Playwright browser download returned HTTP 403 in this environment. Prior browser evidence remains linked below; those are not new passes. The workflow now includes a real Chromium job, which is not a pass until its run returns successfully.

## Previous source-equivalent evidence

- [Chromium workflow and mobile viewport](../reports/final-browser-chromium.txt), [Firefox configured fallback workflow](../reports/final-browser-firefox-fallback.txt), and [screenshot verification](../reports/final-screenshot-verification.txt). Earlier default Firefox startup timed out in the test environment; the successful run used the documented fallback.
- [Independent benchmark](../reports/independent-benchmark.json), [local llama.cpp diagnostic](../reports/final-local-inference.json), [coverage](../reports/final-coverage.txt), and [static Python scan](../reports/final-bandit.txt). The scanner noted only the deliberate seeded simulator RNG (not a security primitive); this is not a penetration test. A genuine local model was not re-run in this documentation pass.
- [Earlier acceptance audit and scope traceability](FINAL-ACCEPTANCE-AUDIT.md).

The repository package does not include private judging materials or voice/media masters. Nothing in source verification establishes native Windows launch, physical GPU performance, field safety, a public hosted service, or hackathon submission.
