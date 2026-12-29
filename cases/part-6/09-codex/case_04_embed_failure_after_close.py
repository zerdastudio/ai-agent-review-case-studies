"""A provider failure after a close escapes before the connection identity check."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, MemoryStore, StoreClosed


class PausedQuery:
    model_id = "paused@2"

    def __init__(self):
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == QUERY:
            self.started.set()
            await self.release.wait()
            raise TimeoutError("provider timed out")
        return [[1.0, 0.0] for _ in texts]


async def reproduce(folder):
    embedder = PausedQuery()
    async with MemoryStore(str(folder / "memory.db"), embedder) as store:
        await store.remember("base")
        old_query = asyncio.create_task(store.recall("base"))
        await embedder.started.wait()
        try:
            await store.close()
            await store.open()
        finally:
            embedder.release.set()

        try:
            await old_query
            outcome = "finished"
        except (StoreClosed, EmbeddingError) as error:
            outcome = type(error).__name__
        hits = (await store.get(1))["hits"]

    print("Expected: StoreClosed or a finished recall.")
    print(f"Got: {outcome}, stored hit count={hits}.")
    return outcome == "EmbeddingError" and hits == 0


logging.disable(logging.CRITICAL)
folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(asyncio.wait_for(reproduce(folder), timeout=10))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
