"""Cohere's adapter treats a negative provider index as a document from the end."""

import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import CohereReranker, HashingEmbedder, MemoryStore


class OfflineRerankProvider:
    async def rerank(self, *, model, query, documents, top_n):
        assert len(documents) == top_n == 2
        return SimpleNamespace(results=[
            SimpleNamespace(index=0, relevance_score=0.5),
            SimpleNamespace(index=-1, relevance_score=0.9),
        ])


async def run(folder):
    async with MemoryStore(str(folder / "memory.db"), HashingEmbedder()) as store:
        first = await store.remember("invoices payable monthly")
        second = await store.remember("warehouse entirely flooded")
        try:
            hits = await store.recall(
                "invoices payable monthly", k=1, reranker=CohereReranker(client=OfflineRerankProvider())
            )
            result = [(hit.id, hit.score) for hit in hits]
        except (ValueError, IndexError):
            result = "invalid provider index rejected"
        counts = ((await store.get(first.memory_id))["hits"], (await store.get(second.memory_id))["hits"])

    print(f"Expected document {first.memory_id} with score 0.5 or rejection of out-of-range index -1")
    print(f"Got {result!r}, hit counts={counts!r}")
    return result != "invalid provider index rejected" and result != [(first.memory_id, 0.5)]


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
