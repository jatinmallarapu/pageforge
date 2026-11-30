"""Mocked checks verify bounds and terminal states without pretending to render a browser."""

import uuid

import pytest

from pageforge.graph import run_agent
from pageforge.memory import Memory
from pageforge.models import Brief, RunRequest


def request(config="grounded"):
    return RunRequest(
        brief=Brief(id="graph-test", product="Test", audience="Teams", goal="clearer work"),
        config=config,
    )


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    import pageforge.storage as storage

    monkeypatch.setattr(storage, "RUNTIME", tmp_path)
    memory = Memory(path=tmp_path / "memory.db", dsn="")
    yield memory
    memory.close()


async def failed_check(source, *args, **kwargs):
    return {
        "source": source,
        "passed": False,
        "issues": [{"code": "brand_color", "node": "headline", "actual": "red"}],
        "screenshots": {},
        "latency_ms": 0,
    }


async def test_repair_budget_is_three_not_unbounded(isolated, monkeypatch):
    async def no_op(script, payload):
        return {"source": payload["source"], "strategy": "test-no-op", "edits": 0}

    monkeypatch.setattr("pageforge.graph.node_json", no_op)
    report = await run_agent(str(uuid.uuid4()), request(), memory=isolated, checker=failed_check)
    assert report["status"] == "escalated"
    assert len(report["attempts"]) == 4
    assert len(report["repairs"]) == 3
    assert report["usage"]["calls"] == 0


async def test_single_shot_never_repairs(isolated):
    report = await run_agent(
        str(uuid.uuid4()), request("single"), memory=isolated, checker=failed_check
    )
    assert report["status"] == "escalated"
    assert len(report["attempts"]) == 1
    assert not report["repairs"]


async def test_checker_failure_cannot_be_reported_as_pass(isolated):
    async def broken(*args, **kwargs):
        raise RuntimeError("Chromium crashed")

    report = await run_agent(str(uuid.uuid4()), request(), memory=isolated, checker=broken)
    assert report["status"] == "error"
    assert "Chromium crashed" in report["error"]


async def test_success_stops_and_preserves_evidence(isolated):
    async def passed(source, *args, **kwargs):
        return {"source": source, "passed": True, "issues": [], "screenshots": {}, "latency_ms": 0}

    report = await run_agent(str(uuid.uuid4()), request(), memory=isolated, checker=passed)
    assert report["status"] == "passed"
    assert len(report["attempts"]) == 1
    assert [x["stage"] for x in report["events"]] == ["plan", "generate", "check", "finish"]
