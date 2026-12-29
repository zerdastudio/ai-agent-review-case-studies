"""A supported partial reembed hides valid memories from one of its two spaces."""
import asyncio
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore

logging.getLogger("vector_memory").disabled = True


class Fixed:
    model_id = "provider@native"

    def __init__(self, size, batches=None):
        self.size = size
        self.batches = batches

    async def embed(self, texts, kind):
        if self.batches is not None:
            if not self.batches:
                raise ConnectionError("provider stopped")
            self.batches -= 1
        slots = {"first": 0, "second": 1, "third": 2}
        return [[float(i == slots[text]) for i in range(self.size)] for text in texts]


async def run(path):
    async with MemoryStore(str(path), Fixed(3)) as store:
        for text in ("first", "second", "third"):
            await store.remember(text)
        try:
            # One request discovers the target size and the next moves the first memory.
            await store.reembed(Fixed(4, batches=2), batch=1)
        except EmbeddingError:
            pass
        else:
            raise AssertionError("Reembedding should fail after moving the first row")

    with sqlite3.connect(path) as conn:
        rows = conn.execute("SELECT text, dims FROM memories ORDER BY id").fetchall()
    conn.close()
    assert rows == [("first", 4), ("second", 3), ("third", 3)]
    print(f"SQLite rows after partial reembed: {rows}")
    print("Expected four-dimensional recall to return ['first'].")
    async with MemoryStore(str(path), Fixed(4)) as store:
        try:
            got = [hit.text for hit in await store.recall("first")]
        except EmbeddingError as exc:
            got = f"EmbeddingError: {exc}"
    print(f"Got: {got}")
    return got != ["first"]


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder / "memory.db")))
finally:
    shutil.rmtree(folder)
