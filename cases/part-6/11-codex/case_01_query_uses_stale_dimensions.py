"""A query races with removal of the last row in a stamp's previous size."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class ChangingModel:
    model_id = "provider@native"

    def __init__(self):
        self.size = 2
        self.query_started = asyncio.Event()
        self.release_query = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == "query":
            self.query_started.set()
            await self.release_query.wait()
        return [[1.0] + [0.0] * (self.size - 1) for _ in texts]


async def reproduce(folder):
    model = ChangingModel()
    chain = EmbedderChain([model, HashingEmbedder(name="backup")])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        old = await store.remember("previous memory")
        pending = asyncio.create_task(store.recall("current memory"))
        try:
            await asyncio.wait_for(model.query_started.wait(), timeout=3)
            await store.forget(old.memory_id)
            model.size = 3
            new = await store.remember("current memory")
        finally:
            model.release_query.set()
        first = [hit.id for hit in await asyncio.wait_for(pending, timeout=3)]
        retry = [hit.id for hit in await store.recall("current memory")]
        spaces = (await store.stats())["by_model"]
        print(f"Expected both queries to find the current memory in {spaces}: {[new.memory_id]}")
        print(f"Got overlapping query: {first}; fresh query: {retry}")
        return first != retry and retry == [new.memory_id] and spaces == {model.model_id: 1}


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
