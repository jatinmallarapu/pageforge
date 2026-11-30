"""The real pgvector adapter is exercised by CI when its service DSN is provided."""

import os

import pytest

from pageforge.memory import Memory


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Postgres service not configured")
def test_pgvector_roundtrip_and_brand_isolation():
    memory = Memory(dsn=os.environ["TEST_DATABASE_URL"])
    memory.add("ci-brand", "field work", {"code": "brand_font", "resolution": "Use allowed family"})
    assert memory.search("ci-brand", "field work")[0]["code"] == "brand_font"
    assert memory.search("different-brand", "field work") == []
    memory.close()
