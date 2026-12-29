import asyncio
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore


class Embedder:
    model_id = "provider-model@native"

    def __init__(self, dimensions, fail_at=None):
        self.dimensions = dimensions
        self.fail_at = fail_at
        self.calls = 0

    async def embed(self, texts, kind):
        self.calls += 1
        if self.calls == self.fail_at:
            raise ConnectionError("provider failed after one batch was committed")
        return [[1.0] + [0.0] * (self.dimensions - 1) for _ in texts]


async def reproduce(path):
    async with MemoryStore(str(path), Embedder(2), update_distance=0) as store:
        for text in ("first fact", "second fact", "third fact"):
            await store.remember(text)
        try:
            await store.reembed(Embedder(3, fail_at=3), batch=1)
        except EmbeddingError:
            pass

    conn = sqlite3.connect(path)
    try:
        spaces = conn.execute("SELECT id, dims FROM memories ORDER BY id").fetchall()
    finally:
        conn.close()
    print(f"SQLite rows (id, dimensions): {spaces}")
    print("Expected: a 3-dimensional query finds memory 1 in its own space.")
    async with MemoryStore(str(path), Embedder(3)) as store:
        try:
            result = [hit.id for hit in await store.recall("first fact")]
        except EmbeddingError as error:
            result = f"EmbeddingError: {error}"
    print(f"Got: {result}")
    return spaces == [(1, 3), (2, 2), (3, 2)] and result != [1]


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
