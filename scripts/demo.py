"""A standard-library client verifies the Compose queue all the way to browser evidence."""

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

origin = os.getenv("PAGEFORGE_API", "http://127.0.0.1:8078")


def fetch(path, data=None):
    request = urllib.request.Request(
        origin + path,
        data=json.dumps(data).encode() if data else None,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


for _ in range(60):
    try:
        fetch("/health")
        break
    except (urllib.error.URLError, TimeoutError):
        time.sleep(1)
else:
    raise SystemExit("API did not become ready")
payload = json.loads((Path(__file__).resolve().parents[1] / "examples/brief.json").read_text())
payload["audiences"] = ["Independent creative teams", "Growing operations teams"]
identifiers = fetch("/runs", payload)["ids"]
for _ in range(180):
    reports = [fetch("/runs/" + identifier) for identifier in identifiers]
    if all(report["status"] in {"passed", "escalated", "error"} for report in reports):
        break
    time.sleep(2)
else:
    raise SystemExit("Demo timed out")
for report in reports:
    print(report["id"], report["status"], "browser checks:", len(report["attempts"]))
    if report["status"] != "passed":
        raise SystemExit(report.get("error", "Demo did not pass"))
print("Two variants verified. Open http://localhost:3000")
