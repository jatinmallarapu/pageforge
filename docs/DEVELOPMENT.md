# Development and provider configuration

Use Python 3.11/3.12 and Node 22.16+. `package-lock.json` pins the JavaScript graph. `requirements.lock.txt` constrains the tested Python dependency graph. The application supports Linux Docker and trusted local fixtures on Windows.

`make test` runs Python contracts and AST preservation tests. `make smoke` runs four briefs, ten single-defect pages and four clean controls in real Chromium, then applies the fixture regression gate. It also runs the separate keyboard fixture cohort and writes its evidence to `runtime/smoke-results/keyboard.json`. `make eval` runs thirty held-out briefs in four configurations, ten disjoint warm-up briefs, a hundred single-defect pages and thirty clean controls. It starts a credential-free persistent Chromium worker for the fixture queue, then requests a graceful stop. Results are written after every completed case; incomplete runs do not receive a successful summary.

The CI has two jobs: Python/AST tests plus a browser smoke with a real pgvector service, and a separate Compose build/queue/demo test. Docker is unavailable on the development laptop, so the Compose claim must be backed by the CI job rather than a local mock.

## Keyboard findings

PageForge presses Tab in Chromium and samples up to 80 distinct focus stops in the main document at each viewport. `keyboard:focus-invisible` checks computed changes to focus styling on the element, ancestors and pseudo-elements. `keyboard:tab-order` flags a positive `tabindex` that moves backwards through the DOM or a backwards step between visibly reordered flex or grid siblings. Findings include the focused element selector and viewport. The keyboard probe runs after the standard screenshot so the screenshot keeps its original focus state.

The keyboard fixture report tracks missed seeds and false positives separately from the axe findings and original smoke gate. The probe covers common CSS indicators and clear order reversals. Manual review is still needed for indicator contrast, clipping, overlays, screen-reader order, interactive state changes, shadow roots and iframes.

## Live models are opt-in

Set `PAGEFORGE_ALLOW_LIVE=1`, `OPENAI_API_KEY` and an explicit model in `.env`; restart the Compose API and worker. The viewer intentionally uses fixtures by default. A live run can be submitted through `/docs` with `provider: openai`. `ollama` uses an OpenAI-compatible server configured through `OLLAMA_BASE_URL`; the selected model must support the structured-output schema. Some Ollama models will not, and failures escalate rather than being silently reinterpreted.

Never commit `.env`. Provider credentials are given only to the Python worker, not the network-isolated browser service. Token usage is recorded. Set the two per-million-token price variables yourself; costs remain `null` when prices are absent. Price assumptions are not inferred from outdated pricing tables. The metric excludes compute and storage. Each generation/repair response has a 6,000-token output cap; the repair loop is bounded. The SDK retries a transient request once, which can add billed calls, so this is not a hard dollar-budget enforcement system.

An optional `python -m pageforge.judge RUN_ID` makes a live OpenAI call to critique copy. It is advisory, uncalibrated and not invoked by the fixture benchmark or default demo. Do not describe its scores as human agreement.

## Run layout

Each UUID has an atomic `runtime/runs/UUID/report.json`, numbered attempt folders, generated source, built assets and three PNG screenshots per check. Reports include findings, trace events, source hashes, token usage and before/after source for each repair. The API validates identifiers and viewport names before reading artifacts. The viewer shows these screenshots instead of executing generated JavaScript in its own origin.

The default ports bind to localhost. No authentication is implemented; do not publish the demo API directly to the Internet. Persistent data lives in named Compose volumes. `docker compose down` stops services without removing those volumes.
