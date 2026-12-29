import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import CohereReranker, HashingEmbedder, MemoryStore


class OfflineReranker(CohereReranker):
    """Use the real score adapter with an in-process endpoint."""

    def __init__(self):
        super().__init__(client=SimpleNamespace(rerank=self.respond))

    async def respond(self, *, model, query, documents, top_n):
        assert documents == ["apple", "banana"]
        results = [
            SimpleNamespace(index=0, relevance_score=0.9),
            SimpleNamespace(index=1, relevance_score=0.1),
            SimpleNamespace(index=-1, relevance_score=1.0),
        ]
        return SimpleNamespace(results=results)


async def reproduce(folder):
    async with MemoryStore(folder / "memory.db", HashingEmbedder(8)) as store:
        apple = await store.remember("apple")
        banana = await store.remember("banana")
        try:
            hits = await store.recall("apple", k=1, reranker=OfflineReranker())
            outcome = [(hit.text, hit.score) for hit in hits]
        except (ValueError, IndexError) as error:
            outcome = type(error).__name__
        return outcome, (await store.get(apple.memory_id))["hits"], (await store.get(banana.memory_id))["hits"]


folder = Path(tempfile.mkdtemp())
try:
    outcome, apple_hits, banana_hits = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: apple scored 0.9 is first, or the malformed reply is rejected.")
print(f"Got: recall={outcome!r}, recorded hits for apple={apple_hits}, banana={banana_hits}")
sys.exit(1 if outcome == [("banana", 1.0)] and (apple_hits, banana_hits) == (0, 1) else 0)
