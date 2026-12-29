"""A query embedding begun before reembed rejects a size already in the file."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, MemoryStore


class Model:
    model_id = "model@native"

    def __init__(self, size):
        self.size = size

    async def embed(self, texts, kind):
        return [
            [0.0, 1.0] + [0.0] * (self.size - 2) if text == "second"
            else [1.0] + [0.0] * (self.size - 1)
            for text in texts
        ]


class PausedQuery(Model):
    def __init__(self):
        super().__init__(3)
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == QUERY and not self.started.is_set():
            self.started.set()
            await self.release.wait()
        return await super().embed(texts, kind)


class Migration(Model):
    def __init__(self):
        super().__init__(4)
        self.second_waiting = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["second"]:
            self.second_waiting.set()
            await self.release.wait()
        return await super().embed(texts, kind)


async def reproduce(folder):
    query_model = PausedQuery()
    migration = Migration()
    async with MemoryStore(str(folder / "memory.db"), query_model) as store:
        await store.remember("first")
        await store.remember("second")
        query_model.size = 4

        query = asyncio.create_task(store.recall("first"))
        await query_model.started.wait()
        moving = asyncio.create_task(store.reembed(migration, batch=1))
        try:
            await migration.second_waiting.wait()
            control = [hit.text for hit in await store.recall("first")]
            query_model.release.set()
            try:
                result = [hit.text for hit in await query]
            except EmbeddingError as error:
                result = f"{type(error).__name__}: {error}"
        finally:
            query_model.release.set()
            migration.release.set()
            await moving

    print("Expected: both queries see ['first'], the memory already moved to size 4.")
    print(f"Got: query begun before migration={result}")
    print(f"Got: query begun during migration={control}")
    return isinstance(result, str) and "whose vectors here have 3" in result and control == ["first"]


logging.disable(logging.CRITICAL)
folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(asyncio.wait_for(reproduce(folder), timeout=10))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
