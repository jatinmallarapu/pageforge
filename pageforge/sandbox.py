"""Untrusted live generations use the isolated queue; local execution is fixture-only."""

import asyncio
import json
import os
import uuid
from pathlib import Path

from .models import Brand, Brief
from .storage import ROOT, RUNTIME, run_dir


async def node_json(script: str, payload: dict, timeout: int = 120) -> dict:
    # No API credentials are inherited by the browser/build subprocess.
    env = {
        key: value
        for key, value in os.environ.items()
        if key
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
            "PF_CONTAINER",
        }
    }
    process = await asyncio.create_subprocess_exec(
        "node",
        str(ROOT / script),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=ROOT,
        env=env,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(json.dumps(payload).encode()), timeout
        )
    except TimeoutError:
        process.kill()
        await process.wait()
        raise RuntimeError("Sandbox execution exceeded its time budget") from None
    if process.returncode:
        raise RuntimeError(stderr.decode(errors="replace")[-2000:])
    return json.loads(stdout)


async def check(
    source: str, brief: Brief, brand: Brand, run_id: str, attempt: int, *, fixture: bool
) -> dict:
    folder = run_dir(run_id) / f"attempt-{attempt}"
    payload = {
        "source": source,
        "brief": brief.model_dump(),
        "brand": brand.model_dump(),
        "folder": str(folder),
    }
    mode = os.getenv("PAGEFORGE_SANDBOX", "trusted_local")
    if mode == "trusted_local":
        if not fixture:
            raise RuntimeError("Live model code requires PAGEFORGE_SANDBOX=file_queue in Docker")
        return await node_json("sandbox/check.mjs", payload)
    if mode == "trusted_queue" and not fixture:
        raise RuntimeError("Trusted local queues accept fixtures only")
    if mode not in {"file_queue", "trusted_queue"}:
        raise RuntimeError("Unknown sandbox mode")
    queue = Path(os.getenv("PAGEFORGE_QUEUE", str(RUNTIME / "sandbox_queue")))
    queue.mkdir(parents=True, exist_ok=True)
    identifier = str(uuid.uuid4())
    request = queue / f"{identifier}.request.json"
    temporary = request.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload), encoding="utf-8")
    temporary.replace(request)
    result = queue / f"{identifier}.result.json"
    for _ in range(480):
        if result.exists():
            report = json.loads(result.read_text(encoding="utf-8"))
            if "error" in report:
                raise RuntimeError(report["error"])
            return report
        await asyncio.sleep(0.25)
    raise RuntimeError("Isolated browser queue timed out")
