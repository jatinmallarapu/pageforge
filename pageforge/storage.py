"""Atomic report writes make queued and local runs use the same artifact layout."""

import json
import os
import re
from pathlib import Path

ROOT = Path(os.getenv("PAGEFORGE_ROOT", str(Path(__file__).resolve().parents[1]))).resolve()
RUNTIME = Path(os.getenv("PAGEFORGE_RUNTIME", str(ROOT / "runtime"))).resolve()


def run_dir(run_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f-]{36}", run_id):
        raise ValueError("Invalid run identifier")
    return RUNTIME / "runs" / run_id


def write_report(run_id: str, report: dict) -> None:
    folder = run_dir(run_id)
    folder.mkdir(parents=True, exist_ok=True)
    pending = folder / "report.json.tmp"
    pending.write_text(json.dumps(report, indent=2), encoding="utf-8")
    pending.replace(folder / "report.json")


def read_report(run_id: str) -> dict:
    return json.loads((run_dir(run_id) / "report.json").read_text(encoding="utf-8"))


def recent_runs() -> list[dict]:
    paths = sorted(
        (RUNTIME / "runs").glob("*/report.json"), key=lambda p: p.stat().st_mtime, reverse=True
    )
    reports = []
    for path in paths[:80]:
        try:
            reports.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue  # An unfinished writer must not break the viewer's run list.
    return reports
