"""Recheck an explicit unique defect matrix without rerunning unaffected agent trajectories."""

import asyncio
import hashlib
import json
import os
import time
import uuid
from collections import Counter
from datetime import datetime, timezone

from evals.run_eval import persist, wilson
from pageforge.fixtures import page
from pageforge.models import RunRequest
from pageforge.sandbox import check
from pageforge.storage import ROOT, RUNTIME


async def main():
    output = ROOT / "evals/results"
    summary = json.loads((output / "summary.json").read_text())
    assert summary["scope"] == "full" and summary["status"] == "complete"
    for name, expected in {**summary["source_sha256"], **summary["input_sha256"]}.items():
        assert (
            hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            == expected
        ), name
    matrix_path = ROOT / "evals/seeded_bugs/cases.json"
    cases = json.loads(matrix_path.read_text())
    assert len(cases) == len({(x["brief_id"], x["injected"]) for x in cases}) == 100
    briefs = {
        r.brief.id: r
        for r in [
            RunRequest.model_validate_json(p.read_text())
            for p in sorted((ROOT / "evals/briefs").glob("*.json"))
        ]
    }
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
    started = time.perf_counter()
    results = []
    try:
        for _ in range(120):
            if (queue / "READY").exists():
                break
            await asyncio.sleep(0.25)
        else:
            raise RuntimeError("Browser startup timed out")
        summary["status"] = "refining_seeded_matrix"
        persist(output / "summary.json", summary)
        for case in cases:
            request = briefs[case["brief_id"]]
            report = await check(
                page(request.brief, request.brand, [case["injected"]]),
                request.brief,
                request.brand,
                str(uuid.uuid4()),
                0,
                fixture=True,
            )
            codes = sorted({x["code"] for x in report["issues"]})
            results.append(
                {
                    **case,
                    "caught": case["injected"] in codes,
                    "observed": codes,
                    "viewports": list(report["viewports"]),
                }
            )
            persist(output / "seeded_bugs.json", results)
            if len(results) % 10 == 0:
                print(
                    f"Unique seeded cases: {len(results)}/100; caught {sum(x['caught'] for x in results)}",
                    flush=True,
                )
        hits = sum(x["caught"] for x in results)
        script = ROOT / "evals/seeded_unique.py"
        summary.update(
            status="complete",
            caught=hits,
            catch_rate=hits / 100,
            catch_rate_wilson_95=wilson(hits, 100),
            defects_per_class=dict(Counter(x["injected"] for x in results)),
            n_unique_brief_defect_pairs=100,
            seeded_design="explicit 100 unique brief/defect pairs, 10 cases per defect class",
            seeded_matrix_completed_at=datetime.now(timezone.utc).isoformat(),
            seeded_matrix_duration_seconds=time.perf_counter() - started,
        )
        summary["source_sha256"]["evals/seeded_unique.py"] = hashlib.sha256(
            script.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        summary["input_sha256"]["evals/seeded_bugs/cases.json"] = hashlib.sha256(
            matrix_path.read_bytes().replace(b"\r\n", b"\n")
        ).hexdigest()
        persist(output / "summary.json", summary)
        print(f"Completed: {hits}/100 distinct combinations caught", flush=True)
    finally:
        (queue / "STOP").write_text("stop")
        try:
            await asyncio.wait_for(daemon.wait(), 15)
        except TimeoutError:
            daemon.kill()
            await daemon.wait()


if __name__ == "__main__":
    asyncio.run(main())
