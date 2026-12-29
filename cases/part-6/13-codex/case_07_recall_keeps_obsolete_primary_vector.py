"""Recall loses a hit when a successful query answer goes stale during migration."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, MemoryStore, QUERY

logging.disable(logging.CRITICAL)

FACT = "client pays monthly"


class Model:
    model_id = "text-model@native"

    def __init__(self, size):
        self.size = size

    async def embed(self, texts, kind):
        return [[1.0] + [0.0] * (self.size - 1) for _ in texts]


class PausingPrimary(Model):
    def __init__(self):
        super().__init__(3)
        self.pause = False
        self.requested = asyncio.Event()
        self.resume = asyncio.Event()

    async def embed(self, texts, kind):
        if self.pause and kind == QUERY:
            self.requested.set()
            await self.resume.wait()
        return await super().embed(texts, kind)


async def exercise(folder):
    primary = PausingPrimary()
    backup = Model(4)
    chain = EmbedderChain([primary, backup])
    async with MemoryStore(str(folder / "memory.db"), chain) as store:
        await store.remember(FACT)
        before = [hit.text for hit in await store.recall(FACT)]
        primary.pause = True
        pending = asyncio.create_task(store.recall(FACT))
        try:
            await asyncio.wait_for(primary.requested.wait(), 2)
            moved = await store.reembed(backup)
        finally:
            primary.resume.set()
        crossing = [hit.text for hit in await pending]
        after = [hit.text for hit in await store.recall(FACT)]
        print(f"Expected: {before} before migration and {after} after it")
        print(f"Got from recall spanning the migration: {crossing}; rows moved: {moved}")
        return before == after == [FACT] and crossing == [] and moved == 1


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
