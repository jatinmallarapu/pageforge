"""Audit one already-verified page, keeping performance evidence separate from agent evals."""

import argparse
import json
import subprocess

from pageforge.storage import ROOT, recent_runs, run_dir

parser = argparse.ArgumentParser()
parser.add_argument("--output", default="evals/results/lighthouse.json")
args = parser.parse_args()
report = next(r for r in recent_runs() if r["status"] == "passed")
folder = run_dir(report["id"]) / f"attempt-{report['attempts'][-1]['index']}"
result = subprocess.run(
    ["node", str(ROOT / "sandbox/lighthouse.mjs"), str(folder)],
    capture_output=True,
    text=True,
    check=True,
    timeout=180,
)
output = ROOT / args.output
output.parent.mkdir(parents=True, exist_ok=True)
data = json.loads(result.stdout)
output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(json.dumps(data, indent=2))
