"""A cancelled recall counts a hit after the caller received no answer."""

import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, HashingEmbedder, MemoryStore


class SignalEmbedder(HashingEmbedder):
    def __init__(self):
        super().__init__()
        self.query_embedded = asyncio.Event()

    async def embed(self, texts, kind):
        vectors = await super().embed(texts, kind)
        if kind == QUERY:
            self.query_embedded.set()
        return vectors


async def run(folder):
    path = folder / "memory.db"
    embedder = SignalEmbedder()
    async with MemoryStore(str(path), embedder) as store:
        answer = await store.remember("The treasurer signs invoices.")
        blocker = sqlite3.connect(path)
        blocker.execute("BEGIN IMMEDIATE")
        task = asyncio.create_task(store.recall("invoices"))
        try:
            await asyncio.wait_for(embedder.query_embedded.wait(), timeout=2)
            # Let the worker enter SQLite's busy wait after query embedding has finished.
            await asyncio.sleep(0.15)
            task.cancel()
            try:
                reply = f"{len(await task)} returned hits"
            except asyncio.CancelledError:
                reply = "CancelledError"
        finally:
            blocker.rollback()
            blocker.close()
        hits = (await store.get(answer.memory_id))["hits"]

    print("Expected CancelledError and 0 counted hits because no answer was returned")
    print(f"Got {reply} and {hits} counted hits")
    return reply == "CancelledError" and hits != 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
