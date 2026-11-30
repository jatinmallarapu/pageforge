"""Redis/arq workers fan variants out without losing the per-variant report lifecycle."""

import os

from arq.connections import RedisSettings

from .graph import run_agent
from .models import RunRequest
from .telemetry import configure


async def execute(ctx, run_id: str, payload: dict):
    return await run_agent(run_id, RunRequest.model_validate(payload))


async def startup(ctx):
    configure()


class WorkerSettings:
    functions = [execute]
    on_startup = startup
    redis_settings = RedisSettings.from_dsn(os.getenv("REDIS_URL", "redis://localhost:6379"))
    max_jobs = 2
    job_timeout = 900
    max_tries = 1  # Completed attempts are not silently re-billed after a worker failure.
    keep_result = 3600
