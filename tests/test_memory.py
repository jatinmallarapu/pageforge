"""Memory recipes must not cross brands or silently duplicate identical evidence."""

from pageforge.memory import Memory, embedding


def test_brand_scope_and_deduplication(tmp_path):
    memory = Memory(path=tmp_path / "memory.db", dsn="")
    recipe = {"code": "brand_color", "resolution": "Use palette tokens"}
    memory.add("brand-a", "garden tools", recipe)
    memory.add("brand-a", "garden tools", recipe)
    assert memory.search("brand-a", "garden tools") == [recipe]
    assert memory.search("brand-b", "garden tools") == []
    memory.close()


def test_stable_unit_vectors_and_empty_query():
    vector = embedding("garden tools")
    assert vector == embedding("garden tools")
    assert abs(sum(x * x for x in vector) - 1) < 1e-10
    assert embedding("") == [0.0] * 256
