import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import CohereReranker, HashingEmbedder, MemoryStore


class OfflineReranker(CohereReranker):
    def __init__(self):
        super().__init__(client=SimpleNamespace(rerank=self.respond))

    async def respond(self, *, model, query, documents, top_n):
        return SimpleNamespace(results=[SimpleNamespace(index=0, relevance_score=10**1000)])


async def reproduce(folder):
    async with MemoryStore(folder / "memory.db", HashingEmbedder()) as store:
        first = await store.remember("standing order")
        try:
            await store.recall("standing order", reranker=OfflineReranker())
            outcome = "success"
        except Exception as error:
            outcome = type(error).__name__
        return outcome, (await store.get(first.memory_id))["hits"]


folder = Path(tempfile.mkdtemp())
try:
    outcome, count = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: ValueError for the oversized integer score, hits=0.")
print(f"Got: {outcome}, hits={count}")
sys.exit(1 if (outcome, count) == ("OverflowError", 0) else 0)
