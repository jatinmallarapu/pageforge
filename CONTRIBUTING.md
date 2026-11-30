# Contributing

Use Python 3.11 or 3.12 and Node 22.16+. Install `pip install -c requirements.lock.txt -e '.[dev]'`, `npm ci` and `npx playwright install chromium`. Run `make test` and `make smoke` before opening a pull request. The smoke suite uses fixtures and real Chromium; no API credential is required.

Keep a regression case with every validator or patcher fix. Never weaken a check just to turn a run green. Report both missed seeded defects and false positives on clean pages. Changes to benchmark sources require regenerating the recorded evidence, or explicitly labeling older results with their source revision.

Use small, current-dated commits. Do not backdate history. Keep credentials in `.env`; do not upload private briefs or customer screenshots. Live-model evaluations must include model identity, token usage, configured prices and test inputs, and must remain separate from fixture results.

Good first contributions: add keyboard/focus regression fixtures, implement advisory tone-judge calibration, or measure raster screenshot differences with a layout-tolerant threshold. Please open an issue with the intended behavior before implementing a new repair operation.
