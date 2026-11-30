"""Startup failures must become terminal reports without exposing credential-like errors."""

import uuid

from pageforge.models import Brief, RunRequest
from pageforge.storage import read_report
from pageforge.worker import execute


async def test_failed_initialization_is_persisted(tmp_path, monkeypatch):
    monkeypatch.setattr("pageforge.storage.RUNTIME", tmp_path)

    async def broken(*args, **kwargs):
        raise RuntimeError("private connection details")

    monkeypatch.setattr("pageforge.worker.run_agent", broken)
    identifier = str(uuid.uuid4())
    request = RunRequest(brief=Brief(id="worker", product="P", audience="A", goal="G"))
    report = await execute({}, identifier, request.model_dump())
    assert report["status"] == "error"
    assert read_report(identifier)["status"] == "error"
    assert "private connection details" not in str(report)
