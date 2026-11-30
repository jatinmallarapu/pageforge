"""Read-only artifact routes expose screenshots, findings and the precise repair history."""

import asyncio
import json
import os
import uuid
from datetime import datetime, timezone

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse

from .graph import run_agent
from .models import RunRequest
from .storage import ROOT, read_report, recent_runs, run_dir, write_report

app = FastAPI(title="PageForge", version="0.1.0")
local_limit = asyncio.Semaphore(2)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "sandbox": os.getenv("PAGEFORGE_SANDBOX", "trusted_local"),
        "queue": "redis" if os.getenv("REDIS_URL") else "local",
        "live_models_enabled": os.getenv("PAGEFORGE_ALLOW_LIVE") == "1",
    }


async def local_job(run_id, request):
    async with local_limit:
        try:
            await run_agent(run_id, request)
        except Exception:
            write_report(
                run_id,
                {
                    "id": run_id,
                    "status": "error",
                    "request": request.model_dump(),
                    "error": "Local worker initialization failed; inspect service logs.",
                    "attempts": [],
                    "repairs": [],
                    "events": [],
                },
            )


@app.post("/runs", status_code=202)
async def create_run(request: RunRequest, background: BackgroundTasks):
    if request.provider != "fixture" and os.getenv("PAGEFORGE_ALLOW_LIVE") != "1":
        raise HTTPException(403, "Live providers require explicit PAGEFORGE_ALLOW_LIVE=1")
    identifiers = []
    jobs = []
    for audience in request.audiences or [request.brief.audience]:
        identifier = str(uuid.uuid4())
        item = request.model_copy(
            update={
                "brief": request.brief.model_copy(update={"audience": audience}),
                "audiences": [],
            }
        )
        write_report(
            identifier,
            {
                "id": identifier,
                "status": "queued",
                "request": item.model_dump(),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "attempts": [],
                "repairs": [],
                "events": [],
            },
        )
        identifiers.append(identifier)
        jobs.append((identifier, item))
    if os.getenv("REDIS_URL"):
        from arq.connections import RedisSettings, create_pool

        try:
            pool = await create_pool(RedisSettings.from_dsn(os.environ["REDIS_URL"]))
            for identifier, item in jobs:
                await pool.enqueue_job("execute", identifier, item.model_dump(), _job_id=identifier)
            await pool.aclose()
        except Exception:
            for identifier, item in jobs:
                write_report(
                    identifier,
                    {
                        "id": identifier,
                        "status": "error",
                        "error": "Queue unavailable; request was not confirmed",
                        "request": item.model_dump(),
                        "attempts": [],
                        "repairs": [],
                    },
                )
            raise HTTPException(503, "Queue unavailable") from None
    else:

        async def run_all():
            await asyncio.gather(*(local_job(identifier, item) for identifier, item in jobs))

        background.add_task(run_all)
    return {"ids": identifiers}


@app.get("/runs")
def list_runs():
    return recent_runs()


@app.get("/runs/{run_id}")
def get_run(run_id: str):
    try:
        return read_report(run_id)
    except (ValueError, FileNotFoundError, json.JSONDecodeError):
        raise HTTPException(404, "Run not found") from None


@app.get("/runs/{run_id}/screenshots/{attempt}/{viewport}")
def screenshot(run_id: str, attempt: int, viewport: str):
    if attempt not in range(4) or viewport not in {"mobile", "tablet", "desktop"}:
        raise HTTPException(404, "Screenshot not found")
    try:
        path = run_dir(run_id) / f"attempt-{attempt}" / f"{viewport}.png"
    except ValueError:
        raise HTTPException(404, "Run not found") from None
    if not path.is_file():
        raise HTTPException(404, "Screenshot not found")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/benchmarks")
def benchmarks():
    path = ROOT / "evals/results/summary.json"
    return json.loads(path.read_text()) if path.exists() else {"status": "unmeasured"}
