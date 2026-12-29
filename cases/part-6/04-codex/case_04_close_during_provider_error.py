import asyncio
import logging
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, HashingEmbedder, MemoryStore, StoreClosed

logging.getLogger("vector_memory").addHandler(logging.NullHandler())


class Embedder(HashingEmbedder):
    def __init__(self):
        super().__init__()
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == QUERY:
            self.started.set()
            await self.release.wait()
            raise RuntimeError("provider unavailable")
        return await super().embed(texts, kind)


async def run(path):
    embedder = Embedder()
    async with MemoryStore(str(path), embedder) as store:
        await store.remember("A deployment window")
        recall = asyncio.create_task(store.recall("deployment"))
        await embedder.started.wait()
        await store.close()
        await store.open()
        embedder.release.set()
        try:
            outcome = await recall
        except (StoreClosed, EmbeddingError) as error:
            outcome = type(error).__name__
        hits = (await store.get(1))["hits"]
        print("expected: StoreClosed and 0 hits after close and reopen")
        print(f"got: {outcome} and {hits} hits")
        return outcome == "EmbeddingError" and hits == 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
