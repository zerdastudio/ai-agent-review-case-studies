"""A malformed score emits an undocumented TypeError."""

import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore


class Unscored:
    async def rerank(self, query, documents):
        return [None for _ in documents]


async def run(folder):
    async with MemoryStore(str(folder / "memory.db"), HashingEmbedder()) as store:
        saved = await store.remember("Invoices payable monthly.")
        try:
            await store.recall("invoices", reranker=Unscored())
            result = "no exception"
        except (TypeError, ValueError) as error:
            result = type(error).__name__
        hits = (await store.get(saved.memory_id))["hits"]

    print("Expected ValueError, hits=0")
    print(f"Got {result}, hits={hits}")
    return result != "ValueError" or hits != 0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
