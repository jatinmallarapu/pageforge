# PageForge

[![CI](https://github.com/jatinmallarapu/pageforge/actions/workflows/ci.yml/badge.svg)](https://github.com/jatinmallarapu/pageforge/actions/workflows/ci.yml)
![MIT](https://img.shields.io/badge/license-MIT-green)

**An open-source agent that turns a marketing brief into tested, on-brand React variants, verifies them in a real browser, and repairs its own code.** A Next.js workbench exposes the screenshots, exact DOM findings and targeted edits behind every pass or escalation.

The no-key fixture demo exercises the same LangGraph, Vite, Chromium and ts-morph pipeline as the configurable model provider. Fixture results are software-validation evidence, **not an estimate of live LLM generation quality**. No conversion uplift or customer outcomes are claimed.

## Architecture

```mermaid
flowchart LR
  Viewer[Next.js workbench] --> API[FastAPI]
  API --> Redis[Redis / arq variants]
  Redis --> Graph[LangGraph worker]
  Graph --> Plan[Plan sections]
  Plan --> Generate[Generate React / TSX]
  Generate --> Queue[File queue]
  Queue --> Browser[Isolated Vite + Chromium]
  Browser --> Validate[Brand / layout / axe / copy]
  Validate --> Gate{Pass?}
  Gate -->|No, budget remains| AST[DOM-grounded ts-morph repair]
  AST --> Queue
  Gate -->|Yes| Evidence[Screenshots + report]
  Gate -->|Budget exhausted| Human[Human review]
  Graph <--> Memory[Brand-scoped pgvector recipes]
  Graph --> Traces[OpenTelemetry / Jaeger]
  Evidence --> Viewer
```

## Quickstart

Requires Docker Compose and Python 3.11+ for the small demo client. Run these three commands after cloning:

```bash
cp .env.example .env
docker compose up --build -d
make demo
```

Open **http://localhost:3000**. The first build downloads Chromium and dependencies; later starts reuse the images. Two audience variants are queued independently. API docs: http://localhost:8078/docs. Traces: http://localhost:16686. The default provider is `fixture`; no API key or paid call is required.

Without Docker, only the trusted fixture provider is allowed:

```bash
python -m venv .venv
# Activate your virtual environment first.
pip install -c requirements.lock.txt -e '.[dev]'
npm ci && npx playwright install chromium
python -m uvicorn pageforge.api:app --port 8078
# In another terminal: npm run viewer
```

Windows can run `python scripts/demo.py` instead of `make demo`. See [development and live-provider setup](docs/DEVELOPMENT.md).

## How validation works

Every generation is built with Vite, then rendered in actual Chromium at **390×844**, **768×1024** and **1440×1000**. A failed build or runtime exception cannot earn a pass.

| Contract | Browser evidence | Repair behavior |
|---|---|---|
| Brand | Computed colors, font family and spacing vs brand tokens | Literal JSX style edits |
| Layout | Bounding boxes outside each viewport | Targeted width/max-width edits |
| Accessibility | axe-core serious/critical findings plus heading order | Safe supported attribute edits; otherwise escalation |
| Copy | Visible CTA, required disclaimer, banned phrases, required sections | Targeted text/CTA edits |
| Source mapping | Stable `data-pf-id`, component file and source line | Patch targets the exact JSX node |

The patcher uses ts-morph to find nodes and edit literal style objects or AST-located children. It checks the **source hash before applying edits**, limits the patch batch, rejects arbitrary properties and escapes inserted text. It does not regenerate unrelated components. Three repairs means **at most four browser checks**. `pass@3` counts the first three checks, not three repairs.

Failures and fixes are brand-scoped. PostgreSQL/pgvector stores deterministic 256-dimensional hashing vectors; SQLite offers the same retrieval contract for local demos. These are lexical hashing vectors, not a paid or learned semantic embedding model. [Implementation and measurement details](docs/METHODOLOGY.md).

## Results

The smoke suite caught **10/10 injected defect types**, with **0 false positives on four clean controls**. Nineteen Python unit tests and four AST patcher tests passed locally; PostgreSQL integration is exercised separately in CI. The full 30-brief / 100-defect benchmark is running; its table will be published from the generated JSON, not estimates.

Live OpenAI/Ollama quality, API cost and generation latency have **not been measured**. An advisory copy judge is implemented but uncalibrated and never overrides deterministic browser failures.

## What did not work

- **Computed auto margins looked off-brand.** A centered container's computed margin can be 160px without violating a spacing scale. The validator now distinguishes CSS `auto` using Typed OM; clean controls guard against the regression.
- **Whole-file repair loses precision.** The fixture baseline deliberately fixes one failure class per turn; grounded repair can edit several exact nodes. This controlled design tests orchestration and preservation, not which prompting method is better for a real model.
- **A green build does not imply a usable page.** Missing CTA, contrast failures and mobile overflow survive transpilation. Every repaired page must be checked again in the browser.

## Limitations

This is a single-user research workbench, not a hardened multi-tenant execution platform or a conversion-optimization product. The sandbox has no credentials or network and runs with a read-only root filesystem, resource limits and dropped capabilities. Its artifact volume is shared between jobs; that is not tenant isolation. Local mode executes only this repository's trusted fixtures. Live model code requires the Docker queue path and explicit opt-in.

Vite checks buildability, not full TypeScript semantics for arbitrary generated components. The viewer itself is built with strict TypeScript. axe checks are valuable but incomplete; keyboard, screen-reader and human visual reviews remain necessary. No brand validator can prove subjective quality or legal compliance. A three-viewport pass does not establish every responsive breakpoint. [Threat model](docs/SECURITY.md).

## Roadmap

- Measure a fixed live-model cohort with published token usage, pricing and repeated seeds.
- Add human-calibrated tone judging and keyboard/focus fixtures.
- Replace the shared artifact volume with per-job disposable sandboxes for tenant isolation.
- Add layout-tolerant visual regression thresholds and memory ablations across independent briefs.

Personal project, not affiliated with Coframe. Synthetic briefs and fixture copy; no customer data. [MIT license](LICENSE) · [Contributing](CONTRIBUTING.md) · [Failure-analysis article](docs/ARTICLE.md).
