import asyncio
from contextlib import closing
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore

logging.disable(logging.CRITICAL)


class Model:
    model_id = "model@native"

    def __init__(self, size, fail_on=None):
        self.size = size
        self.fail_on = fail_on

    async def embed(self, texts, kind):
        if self.fail_on in texts:
            raise ConnectionError("provider failed after the first move")
        return [[1.0] + [0.0] * (self.size - 1) for _ in texts]


async def reproduce(folder):
    path = folder / "memory.db"
    async with MemoryStore(str(path), Model(2), update_distance=0) as memory:
        for text in ("moved fact", "second fact", "third fact"):
            await memory.remember(text)
        try:
            await memory.reembed(Model(3, fail_on="second fact"), batch=1)
        except EmbeddingError:
            pass
        spaces = (await memory.stats())["by_model"]
        print("Active spaces:", spaces)
        with closing(sqlite3.connect(path)) as conn:
            target_rows = conn.execute(
                "SELECT text FROM memories WHERE status = 'active' AND model_id = ? AND dims = ?",
                ("model@native", 3),
            ).fetchall()
        print("Rows in the target space:", target_rows)
        memory.chain = EmbedderChain([Model(3)])
        try:
            got = [hit.text for hit in await memory.recall("moved fact")]
        except EmbeddingError as exc:
            got = f"{type(exc).__name__}: {exc}"
        print("Expected: ['moved fact'] from the three-dimensional space")
        print("Got:", got)
        return target_rows == [("moved fact",)] and got != ["moved fact"]


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
