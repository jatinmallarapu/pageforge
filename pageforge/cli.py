"""The demo and benchmark share the production graph rather than a separate happy path."""

import argparse
import asyncio
import json
import uuid
from pathlib import Path

from .graph import run_agent
from .models import RunRequest


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", type=Path)
    args = parser.parse_args()
    request = RunRequest.model_validate_json(args.request.read_text(encoding="utf-8"))
    report = await run_agent(str(uuid.uuid4()), request)
    print(
        json.dumps(
            {
                "id": report["id"],
                "status": report["status"],
                "attempts": len(report["attempts"]),
                "usage": report["usage"],
            },
            indent=2,
        )
    )
    if report["status"] not in {"passed", "escalated"}:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
