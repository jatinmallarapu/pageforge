"""Brand-scoped failure recipes use reproducible hashing vectors, not an embedding API."""

import hashlib
import json
import math
import os
import re
import sqlite3

from .storage import RUNTIME


def embedding(text: str) -> list[float]:
    values = [0.0] * 256
    for token in re.findall(r"[a-z_]+", text.lower()):
        digest = hashlib.blake2b(token.encode(), digest_size=4).digest()
        values[int.from_bytes(digest[:2], "big") % 256] += 1 if digest[2] % 2 else -1
    norm = math.sqrt(sum(x * x for x in values)) or 1
    return [x / norm for x in values]


class Memory:
    def __init__(self, *, path=None, dsn=None):
        self.dsn = dsn if dsn is not None else os.getenv("DATABASE_URL", "")
        self.path = path or RUNTIME / "memory.sqlite3"
        if self.dsn:
            import psycopg

            self.connection = psycopg.connect(self.dsn, autocommit=True)
            self.connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS recipes (id text PRIMARY KEY, brand text NOT NULL, context text NOT NULL, recipe jsonb NOT NULL, vector vector(256) NOT NULL)"
            )
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.connection = sqlite3.connect(self.path, timeout=20)
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS recipes (id TEXT PRIMARY KEY, brand TEXT, context TEXT, recipe TEXT, vector TEXT)"
            )

    def add(self, brand: str, context: str, recipe: dict) -> None:
        value = json.dumps(recipe, sort_keys=True)
        identifier = hashlib.sha256((brand + context + value).encode()).hexdigest()
        vector = json.dumps(embedding(context))
        if self.dsn:
            self.connection.execute(
                "INSERT INTO recipes VALUES (%s,%s,%s,%s::jsonb,%s::vector) ON CONFLICT DO NOTHING",
                (identifier, brand, context, value, vector),
            )
        else:
            self.connection.execute(
                "INSERT OR IGNORE INTO recipes VALUES (?,?,?,?,?)",
                (identifier, brand, context, value, vector),
            )
            self.connection.commit()

    def search(self, brand: str, context: str, limit=5) -> list[dict]:
        query = embedding(context)
        if self.dsn:
            rows = self.connection.execute(
                "SELECT recipe FROM recipes WHERE brand=%s ORDER BY vector <=> %s::vector LIMIT %s",
                (brand, json.dumps(query), limit),
            ).fetchall()
            return [r[0] for r in rows]
        rows = self.connection.execute(
            "SELECT recipe,vector FROM recipes WHERE brand=?", (brand,)
        ).fetchall()
        ranked = sorted(
            rows, key=lambda r: sum(a * b for a, b in zip(query, json.loads(r[1]))), reverse=True
        )
        return [json.loads(row[0]) for row in ranked[:limit]]

    def close(self):
        self.connection.close()
