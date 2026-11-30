# What the experiment measures

The default provider is a deterministic React fixture generator with a documented fault schedule. Vite, Chromium, computed-style checks, axe and ts-morph run for real. There are no API calls, model weights or claims about live-model quality in these measurements.

Thirty distinct audience-specific briefs cover ten synthetic product domains. Ten different calibration briefs warm the memory store, which is then **frozen during held-out evaluation**. Both brief sets and implementation files are fingerprinted. All four configurations use identical held-out briefs, one Evergreen sample brand and viewports. The layouts come from a controlled template family, not independently generated designs.

1. **Single:** render once, with no repair.
2. **Repair:** whole-file fixture regeneration fixes the first reported failure class per turn. This is an intentionally constrained software baseline, not an LLM baseline.
3. **Grounded:** a deterministic fixture repair oracle consumes selectors, computed values and exact source locations; ts-morph applies allowlisted edits.
4. **Memory:** the grounded loop retrieves brand-scoped failure-taxonomy recipes before generation. The fixture generator suppresses those known fault classes. Any improved first-pass rate is therefore a **mechanical test of memory plumbing**, not evidence that retrieval improves real model reasoning.

The experiment cannot establish a causal prompting advantage or generalization to unknown visual defects. Those require live-model runs, repeated seeds and broader independently authored pages. The fixture oracle and fault schedule are public so the limits are inspectable.

## Metrics

- `pass@1`: first check has no gating findings.
- `pass@3`: any of the first three checks passes. There can be up to three repairs/four checks; a fourth-check pass does not count toward `pass@3`.
- Mean repairs: number of attempted repair operations, including unsuccessful repairs.
- Latency: complete graph wall time, including build, browser checks, patching and artifact writes. One development-machine run; not a serving SLO, controlled microbenchmark or confidence interval over machines.
- API cost: zero for fixtures. Live costs are unknown unless explicit input/output prices are configured. Local compute is excluded.
- Seeded defect recall: matching validator code was found for an injected defect. Ten classes × ten cases give 100 single-defect pages. The final explicit matrix in `evals/seeded_bugs/cases.json` uses 100 distinct brief/defect pairs. `make eval` runs the graph benchmark, then `evals.seeded_unique` replaces the preliminary seed schedule with this explicit matrix; unaffected trajectory timings are retained. A defect can trigger several valid findings, but only its matching code counts toward recall.
- Clean false-positive rate: proportion of separately rendered clean pages with any gating finding.

The seeded classes are wrong color, missing CTA, mobile overflow, banned phrase, missing disclaimer, missing image alt, low contrast, wrong font, off-scale spacing and heading-order violation. These cover the implemented rules, not every UI defect. Wilson intervals describe binomial uncertainty for this small synthetic cohort; they do not fix dataset bias.

## Evidence and reproduction

`evals/results/runs.json` contains a row per configuration/brief. `seeded_bugs.json` records the injection and observed codes. `summary.json` contains aggregates, clean controls, the Chromium/Node environment, source hashes and input hashes. Full screenshots and source histories stay in ignored runtime folders; a small demo is committed for review.

Lighthouse runs separately on one already-verified fixture page. Its simulated-mobile scores are performance/audit observations, not agent pass rates, field performance or conversion estimates. Source maps identify the generated component's rendered JSX node. They do not claim to map arbitrary user code through every runtime abstraction.

The project uses the [LangGraph graph API](https://reference.langchain.com/python/langgraph/graph/state/StateGraph/add_conditional_edges), [ts-morph manipulation](https://ts-morph.com/manipulation/) and [OpenAI structured-output parsing](https://github.com/openai/openai-python/blob/main/helpers.md). Structured output constrains shape; it does not guarantee useful code or correct repairs.
