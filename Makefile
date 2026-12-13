.PHONY: up down demo test eval smoke viewer
up:
	docker compose up --build -d
down:
	docker compose down
demo:
	python scripts/demo.py
test:
	python -m pytest -q
	npm run test:patcher
smoke:
	python -m evals.run_eval --smoke --output runtime/smoke-results
	python scripts/check_gate.py runtime/smoke-results/summary.json
	node sandbox/keyboard-fixtures.mjs runtime/smoke-results/keyboard.json
eval:
	python -m evals.run_eval
	python -m evals.seeded_unique
viewer:
	npm run viewer
