import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore

logging.getLogger("vector_memory").disabled = True


class Model:
    model_id = "model@native"

    def __init__(self, vector, pause_query=False):
        self.vector = vector
        self.pause_query = pause_query
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == "query" and self.pause_query:
            self.pause_query = False
            self.started.set()
            await self.release.wait()
        return [self.vector for _ in texts]


async def reproduce(path):
    old = Model([1.0, 0.0])
    new = Model([1.0, 0.0, 0.0], pause_query=True)
    async with MemoryStore(path, old) as store:
        await store.remember("office hours")
        store.chain = EmbedderChain([new])
        query = asyncio.create_task(store.recall("office hours"))
        try:
            await asyncio.wait_for(new.started.wait(), 2)
            moved = await store.reembed(new)
        finally:
            new.release.set()
        try:
            pending = [hit.text for hit in await query]
        except EmbeddingError as error:
            pending = f"{type(error).__name__}: {error}"
        fresh = [hit.text for hit in await store.recall("office hours")]
        return moved, pending, fresh


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        moved, pending, fresh = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: one migration and both queries return ['office hours']")
        print(f"got: moved={moved}, pending={pending!r}, fresh={fresh!r}")
        sys.exit(int(moved == 1 and fresh == ["office hours"] and pending != fresh))
    finally:
        shutil.rmtree(folder)
