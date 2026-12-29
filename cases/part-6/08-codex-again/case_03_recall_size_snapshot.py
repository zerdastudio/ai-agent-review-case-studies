"""A recall rejects the vector of the current space using a pre-embed size snapshot."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbeddingError, MemoryStore


class ResizedEmbedder:
    model_id = "service@native"

    def __init__(self):
        self.size = 2
        self.in_query = asyncio.Event()
        self.release_query = asyncio.Event()

    async def embed(self, texts, kind):
        if kind == QUERY:
            self.in_query.set()
            await self.release_query.wait()
        return [[1.0] + [0.0] * (self.size - 1) for _ in texts]


async def run(folder):
    embedder = ResizedEmbedder()
    async with MemoryStore(folder / "memory.db", embedder) as store:
        await store.remember("A retained fact")
        pending = asyncio.create_task(store.recall("A retained fact"))
        try:
            await asyncio.wait_for(embedder.in_query.wait(), 3)
            embedder.size = 3
            changed = await store.reembed(embedder)
        finally:
            embedder.release_query.set()

        try:
            result = [h.text for h in await asyncio.wait_for(pending, 3)]
        except EmbeddingError as exc:
            result = str(exc)
        control = [h.text for h in await store.recall("A retained fact")]
        print(f"Expected: pending and fresh recall both find {control!r} in the new space")
        print(f"Got: reembed moved {changed}; pending recall: {result}; fresh recall: {control!r}")
        return int(changed == 1 and control == ["A retained fact"]
                   and isinstance(result, str) and "whose vectors here have 2" in result)


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
