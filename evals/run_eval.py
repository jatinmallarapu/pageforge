"""Measure four fixture configurations; never label these numbers as live-model quality."""

import argparse
import asyncio
import hashlib
import json
import os
import platform
import statistics
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from pageforge.fixtures import DEFECTS, page
from pageforge.graph import run_agent
from pageforge.memory import Memory
from pageforge.models import RunRequest
from pageforge.sandbox import check
from pageforge.storage import ROOT, RUNTIME


def persist(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temporary.replace(path)


def wilson(hits: int, total: int) -> list[float]:
    if total == 0:
        return [0.0, 1.0]
    z = 1.96
    center = (hits / total + z * z / (2 * total)) / (1 + z * z / total)
    radius = (
        z
        * ((hits / total * (1 - hits / total) / total + z * z / (4 * total * total)) ** 0.5)
        / (1 + z * z / total)
    )
    return [max(0.0, center - radius), min(1.0, center + radius)]


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "evals/results")
    args = parser.parse_args()
    out = args.output
    queue = RUNTIME / "eval_queues" / str(uuid.uuid4())
    queue.mkdir(parents=True)
    os.environ["PAGEFORGE_SANDBOX"] = "trusted_queue"
    os.environ["PAGEFORGE_QUEUE"] = str(queue)
    env = {
        k: v
        for k, v in os.environ.items()
        if k
        in {
            "PATH",
            "Path",
            "SYSTEMROOT",
            "SystemRoot",
            "TEMP",
            "TMP",
            "HOME",
            "USERPROFILE",
            "LOCALAPPDATA",
            "PLAYWRIGHT_BROWSERS_PATH",
            "PAGEFORGE_QUEUE",
        }
    }
    daemon = await asyncio.create_subprocess_exec(
        "node", str(ROOT / "sandbox/daemon.mjs"), env=env, cwd=ROOT
    )
    start = time.perf_counter()
    all_results, seeded, controls = [], [], []
    memory = Memory(path=queue / "memory.sqlite3", dsn="")
    try:
        for _ in range(120):
            if (queue / "READY").exists():
                break
            if daemon.returncode is not None:
                raise RuntimeError("Fixture browser worker could not start")
            await asyncio.sleep(0.25)
        else:
            raise RuntimeError("Fixture browser worker startup timed out")
        briefs = [
            RunRequest.model_validate_json(p.read_text())
            for p in sorted((ROOT / "evals/briefs").glob("*.json"))
        ]
        briefs = briefs[:4] if args.smoke else briefs
        warmup = sorted((ROOT / "evals/warmup").glob("*.json"))[: 2 if args.smoke else 10]
        # Warm memory on disjoint IDs, then freeze it throughout held-out evaluation.
        for path in warmup:
            request = RunRequest.model_validate_json(path.read_text()).model_copy(
                update={"config": "memory"}
            )
            report = await run_agent(str(uuid.uuid4()), request, memory=memory)
            if report["status"] == "error":
                raise RuntimeError(report.get("error", "Warm-up failed"))
        print("Memory warm-up complete; held-out memory is frozen.", flush=True)
        for config in ["single", "repair", "grounded", "memory"]:
            for index, request in enumerate(briefs):
                report = await run_agent(
                    str(uuid.uuid4()),
                    request.model_copy(update={"config": config}),
                    memory=memory,
                    learn=False,
                )
                attempts = report["attempts"]
                all_results.append(
                    {
                        "config": config,
                        "brief_id": request.brief.id,
                        "run_id": report["id"],
                        "status": report["status"],
                        "pass_at_1": bool(attempts and attempts[0]["passed"]),
                        "pass_at_3": any(x["passed"] for x in attempts[:3]),
                        "repair_iterations": len(report["repairs"]),
                        "initial_findings": len(attempts[0]["issues"]) if attempts else None,
                        "final_findings": len(attempts[-1]["issues"]) if attempts else None,
                        "latency_ms": report["latency_ms"],
                        "usage": report["usage"],
                        "error": report.get("error"),
                        "memory_hits": report.get("memory_hits", 0),
                    }
                )
                persist(out / "runs.json", all_results)
                print(f"{config}: {index + 1}/{len(briefs)} {report['status']}", flush=True)
        for index, request in enumerate(briefs):
            finding = await check(
                page(request.brief, request.brand),
                request.brief,
                request.brand,
                str(uuid.uuid4()),
                0,
                fixture=True,
            )
            controls.append(
                {
                    "brief_id": request.brief.id,
                    "passed": finding["passed"],
                    "codes": sorted({x["code"] for x in finding["issues"]}),
                }
            )
        for index in range(10 if args.smoke else 100):
            request = briefs[index % len(briefs)]
            defect = DEFECTS[index % len(DEFECTS)]
            finding = await check(
                page(request.brief, request.brand, [defect]),
                request.brief,
                request.brand,
                str(uuid.uuid4()),
                0,
                fixture=True,
            )
            observed = sorted({x["code"] for x in finding["issues"]})
            seeded.append(
                {
                    "case": index,
                    "brief_id": request.brief.id,
                    "injected": defect,
                    "caught": defect in observed,
                    "observed": observed,
                    "viewports": list(finding["viewports"]),
                }
            )
            persist(out / "seeded_bugs.json", seeded)
            if index % 10 == 9:
                print(
                    f"Seeded defects: {index + 1}; caught {sum(x['caught'] for x in seeded)}",
                    flush=True,
                )
        table = []
        for config in ["single", "repair", "grounded", "memory"]:
            rows = [x for x in all_results if x["config"] == config]
            table.append(
                {
                    "config": config,
                    "n": len(rows),
                    "pass_at_1": statistics.mean(x["pass_at_1"] for x in rows),
                    "pass_at_3": statistics.mean(x["pass_at_3"] for x in rows),
                    "mean_repairs": statistics.mean(x["repair_iterations"] for x in rows),
                    "mean_latency_ms": statistics.mean(x["latency_ms"] for x in rows),
                    "api_cost_usd": 0.0,
                    "model_calls": 0,
                    "errors": sum(x["status"] == "error" for x in rows),
                }
            )
        hits = sum(x["caught"] for x in seeded)
        source = [
            *ROOT.joinpath("pageforge").glob("*.py"),
            *ROOT.joinpath("sandbox").glob("*.mjs"),
            *ROOT.joinpath("evals").glob("*.py"),
        ]
        summary = {
            "status": "complete",
            "scope": "smoke" if args.smoke else "full",
            "evidence_type": "deterministic_fixture_real_browser",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "python": platform.python_version(),
            "n_briefs": len(briefs),
            "warmup_briefs": len(warmup),
            "memory_frozen_during_eval": True,
            "table": table,
            "seeded_defects": len(seeded),
            "caught": hits,
            "catch_rate": hits / len(seeded),
            "catch_rate_wilson_95": wilson(hits, len(seeded)),
            "clean_controls": controls,
            "clean_false_positive_rate": statistics.mean(not x["passed"] for x in controls),
            "defects_per_class": dict(Counter(x["injected"] for x in seeded)),
            "duration_seconds": time.perf_counter() - start,
            "source_sha256": {
                str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(
                    p.read_bytes().replace(b"\r\n", b"\n")
                ).hexdigest()
                for p in source
            },
            "definitions": {
                "pass_at_1": "first browser check passed",
                "pass_at_3": "passed within first three checks, not three repairs",
                "repairs": "up to three repairs/four checks",
                "cost": "$0 API for fixture provider; excludes local compute",
                "limitation": "Mechanically controlled fixtures do not estimate live LLM quality or causal memory benefit.",
            },
        }
        summary["browser_environment"] = json.loads((queue / "READY").read_text())
        summary["input_sha256"] = {
            str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(
                p.read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for p in [
                *sorted((ROOT / "evals/briefs").glob("*.json")),
                *sorted((ROOT / "evals/warmup").glob("*.json")),
                ROOT / "package-lock.json",
                ROOT / "requirements.lock.txt",
            ]
        }
        if any(row["errors"] for row in table):
            summary["status"] = "failed"
        persist(out / "summary.json", summary)
        print(
            json.dumps(
                {
                    "table": table,
                    "caught": hits,
                    "seeded": len(seeded),
                    "clean_false_positive_rate": summary["clean_false_positive_rate"],
                },
                indent=2,
            ),
            flush=True,
        )
        if any(row["errors"] for row in table):
            raise RuntimeError("Evaluation contains infrastructure errors; inspect runs.json")
    finally:
        memory.close()
        (queue / "STOP").write_text("stop")
        try:
            await asyncio.wait_for(daemon.wait(), 15)
        except TimeoutError:
            daemon.kill()
            await daemon.wait()


if __name__ == "__main__":
    asyncio.run(main())
