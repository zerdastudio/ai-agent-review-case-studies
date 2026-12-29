"""A provider failure wins over the documented close error for an in-flight call."""
import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore, StoreClosed

logging.disable(logging.CRITICAL)


class PausingProvider(HashingEmbedder):
    def __init__(self):
        super().__init__()
        self.started = asyncio.Event()
        self.resume = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["new fact"]:
            self.started.set()
            await self.resume.wait()
            raise ConnectionError("provider unavailable")
        return await super().embed(texts, kind)


async def exercise(folder):
    provider = PausingProvider()
    store = MemoryStore(str(folder / "memory.db"), provider)
    try:
        await store.remember("original fact")
        writing = asyncio.create_task(store.remember("new fact"))
        try:
            await asyncio.wait_for(provider.started.wait(), 2)
            await store.close()
            reopened_count = (await store.stats())["active"]
        finally:
            provider.resume.set()
        try:
            outcome = (await writing).op
        except (StoreClosed, EmbeddingError) as exc:
            outcome = type(exc).__name__
        print("Expected: StoreClosed for the old call")
        print(f"Got: {outcome}; active memories after reopening: {reopened_count}")
        return outcome == "EmbeddingError" and reopened_count == 1
    finally:
        await store.close()


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
