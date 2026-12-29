import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, MemoryStore

logging.disable(logging.CRITICAL)


class Primary:
    model_id = "primary"
    available = True

    async def embed(self, texts, kind):
        if not self.available:
            raise ConnectionError("primary unavailable")
        return [[0.8, 0.6] if text == "new wording" else [1, 0] for text in texts]


class Backup:
    model_id = "backup"

    async def embed(self, texts, kind):
        return [[0, 1] for _ in texts]


async def reproduce(folder):
    primary = Primary()

    async def merge(old, new):
        primary.available = False
        return old  # The existing wording already contains the information.

    async with MemoryStore(str(folder / "memory.db"), EmbedderChain([primary, Backup()]),
                           merger=merge) as memory:
        original = await memory.remember("original wording")

        class DuringRecall:
            async def rerank(self, query, documents):
                decision = await memory.remember("new wording")
                print(f"Concurrent decision: {decision.op}, stamp {decision.model_id}")
                return [1.0] * len(documents)

        hits = await memory.recall("original wording", reranker=DuringRecall())
        row = await memory.get(original.memory_id)
        result = [(hit.text, hit.model_id, hit.distance) for hit in hits]
        print("Expected: [] because a merge moved the only candidate out of the query space")
        print(f"Got: {result}; stored stamp={row['model_id']!r}; stored hits={row['hits']}")
        return row["model_id"] == "backup" and bool(hits)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
