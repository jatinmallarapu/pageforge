"""Optional, uncalibrated copy critique is advisory and cannot override browser failures."""

import argparse
import asyncio
import json

from pydantic import BaseModel, Field

from .providers import Provider
from .storage import read_report, run_dir


class Critique(BaseModel):
    brief_fit: int = Field(ge=1, le=5)
    brand_tone: int = Field(ge=1, le=5)
    unsupported_claims: list[str]
    explanation: str


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id")
    args = parser.parse_args()
    report = read_report(args.run_id)
    provider = Provider("openai")
    critique = await provider.structured(
        Critique,
        json.dumps(
            {
                "task": "Advisory critique only: score 1-5 for brief fit and brand tone; identify unsupported business claims. Never infer conversion lift.",
                "brief": report["request"]["brief"],
                "brand": report["request"]["brand"],
                "source": report["attempts"][-1]["source"],
            }
        ),
    )
    output = {
        "critique": critique.model_dump(),
        "usage": provider.usage(),
        "calibration_status": "not_human_calibrated",
        "affects_release_gate": False,
    }
    (run_dir(args.run_id) / "advisory_judge.json").write_text(json.dumps(output, indent=2))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
