"""API contracts distinguish missing evidence, blocked live calls and queued variants."""

from fastapi.testclient import TestClient

from pageforge.api import app
from pageforge.models import Brief, RunRequest


def test_health_and_missing_artifacts():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/runs/not-a-uuid").status_code == 404
        assert client.get("/runs/not-a-uuid/screenshots/0/desktop").status_code == 404
        assert client.get("/runs/not-a-uuid/screenshots/8/desktop").status_code == 404


def test_live_provider_is_opt_in(monkeypatch):
    monkeypatch.delenv("PAGEFORGE_ALLOW_LIVE", raising=False)
    payload = RunRequest(
        brief=Brief(id="api", product="P", audience="A", goal="G"), provider="openai"
    ).model_dump()
    with TestClient(app) as client:
        assert client.post("/runs", json=payload).status_code == 403


def test_parallel_variants_keep_separate_ids(tmp_path, monkeypatch):
    import pageforge.storage as storage

    monkeypatch.setattr(storage, "RUNTIME", tmp_path)
    monkeypatch.delenv("REDIS_URL", raising=False)
    seen = []

    async def fake_agent(identifier, request):
        seen.append((identifier, request.brief.audience))

    monkeypatch.setattr("pageforge.api.run_agent", fake_agent)
    payload = RunRequest(
        brief=Brief(id="api", product="P", audience="A", goal="G"),
        audiences=["Designers", "Operators"],
    ).model_dump()
    with TestClient(app) as client:
        response = client.post("/runs", json=payload)
    assert response.status_code == 202
    assert len(set(response.json()["ids"])) == 2
    assert {x[1] for x in seen} == {"Designers", "Operators"}
