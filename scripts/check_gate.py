"""The CI gate checks controlled software fixtures, not a promised live-model pass rate."""

import json
import sys
from pathlib import Path

summary = json.loads(Path(sys.argv[1]).read_text())
assert summary["status"] == "complete", "Evaluation did not complete"
assert summary["evidence_type"] == "deterministic_fixture_real_browser"
assert not any(row["errors"] for row in summary["table"]), "Infrastructure errors"
assert summary["catch_rate"] >= 0.9, "Seeded defect detection regressed"
assert summary["clean_false_positive_rate"] <= 0.05, "Clean pages are being rejected"
grounded = next(row for row in summary["table"] if row["config"] == "grounded")
assert grounded["pass_at_3"] == 1, "Known safe fixture repairs regressed"
print("Fixture/browser regression gate passed")
