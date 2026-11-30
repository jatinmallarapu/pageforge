"""Recompute aggregates and fingerprints rather than trusting a polished README table."""

import hashlib
import json
import math
from collections import Counter

from pageforge.storage import ROOT

folder = ROOT / "evals/results"
summary = json.loads((folder / "summary.json").read_text())
runs = json.loads((folder / "runs.json").read_text())
seeded = json.loads((folder / "seeded_bugs.json").read_text())
assert summary["status"] == "complete" and summary["scope"] == "full"
assert summary["evidence_type"] == "deterministic_fixture_real_browser"
assert len(runs) == 120 and len(seeded) == 100
for group in ["source_sha256", "input_sha256"]:
    for name, expected in summary[group].items():
        actual = hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        assert actual == expected, f"Fingerprint differs: {name}"
for row in summary["table"]:
    cohort = [run for run in runs if run["config"] == row["config"]]
    assert len(cohort) == len({run["brief_id"] for run in cohort}) == 30
    for metric in ["pass_at_1", "pass_at_3", "latency_ms"]:
        target = "mean_latency_ms" if metric == "latency_ms" else metric
        assert math.isclose(sum(run[metric] for run in cohort) / 30, row[target], abs_tol=1e-6)
    assert math.isclose(sum(run["repair_iterations"] for run in cohort) / 30, row["mean_repairs"])
    assert not any(run["status"] == "error" for run in cohort)
    assert all(run["usage"]["calls"] == 0 and run["usage"]["api_cost_usd"] == 0 for run in cohort)
assert len({item["case"] for item in seeded}) == 100
assert len({(item["brief_id"], item["injected"]) for item in seeded}) == 100
assert summary["n_unique_brief_defect_pairs"] == 100
assert Counter(item["injected"] for item in seeded) == Counter(summary["defects_per_class"])
assert all(item["caught"] == (item["injected"] in item["observed"]) for item in seeded)
assert sum(item["caught"] for item in seeded) == summary["caught"]
assert summary["catch_rate"] == summary["caught"] / 100
assert len(summary["clean_controls"]) == 30
assert (
    summary["clean_false_positive_rate"]
    == sum(not item["passed"] for item in summary["clean_controls"]) / 30
)
print("Verified 120 run rows, 100 defect rows, 30 controls and all captured fingerprints.")
