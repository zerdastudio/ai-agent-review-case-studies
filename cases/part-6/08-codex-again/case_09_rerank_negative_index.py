"""A malformed provider index scores the last SQLite candidate."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import CohereReranker, MemoryStore


class FixedEmbedder:
    model_id = "fixed@2"

    async def embed(self, texts, kind):
        vectors = {"Invoices": [1.0, 0.0], "Garden": [0.0, 1.0]}
        return [vectors[text] for text in texts]


class OfflineRerankProvider:
    async def rerank(self, *, model, query, documents, top_n):
        assert documents == ["Invoices", "Garden"] and top_n == 2
        return SimpleNamespace(results=[
            SimpleNamespace(index=0, relevance_score=0.8),
            SimpleNamespace(index=-1, relevance_score=1.0),
        ])


async def run(folder):
    async with MemoryStore(folder / "memory.db", FixedEmbedder()) as store:
        await store.remember("Invoices")
        await store.remember("Garden")
        try:
            hits = await store.recall("Invoices", k=1, reranker=CohereReranker(client=OfflineRerankProvider()))
        except (ValueError, IndexError) as exc:
            print(f"Expected: reject invalid provider index or use the valid result; got {type(exc).__name__}")
            return 0
        actual = [(hit.text, hit.score) for hit in hits]
        print("Expected: reject invalid provider index or use the valid result [('Invoices', 0.8)]")
        print(f"Got: {actual!r}")
        return int(actual == [("Garden", 1.0)])


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
