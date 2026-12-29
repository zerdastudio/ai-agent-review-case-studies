import asyncio
import shutil
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, MemoryStore, OverlapReranker

QUERY_TEXT = "café menu"
EXACT = unicodedata.normalize("NFD", QUERY_TEXT)
PARTIAL = "café hours"


class Embedder:
    model_id = "offline@2"

    async def embed(self, texts, kind):
        if kind == QUERY:
            return [[0.0, 1.0] for _ in texts]
        return [[1.0, 0.0] if text == EXACT else [0.0, 1.0] for text in texts]


async def run(path):
    reranker = OverlapReranker()
    scores = await reranker.rerank(QUERY_TEXT, [EXACT, PARTIAL])
    async with MemoryStore(str(path), Embedder()) as store:
        exact = await store.remember(EXACT)
        partial = await store.remember(PARTIAL)
        [hit] = await store.recall(QUERY_TEXT, k=1, reranker=reranker)
    print(f"expected: scores [1.0, 0.5], exact match #{exact.memory_id}")
    print(f"got: scores {scores}, hit #{hit.id} ({hit.text!r})")
    return scores == [0.5, 0.5] and hit.id == partial.memory_id


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
