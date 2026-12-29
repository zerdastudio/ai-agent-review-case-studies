import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"

    async def embed(self, texts, kind):
        return [[0.0, 1.0] if text == "preferred by reranker" else [1.0, 0.0] for text in texts]


class Reranker:
    async def rerank(self, query, documents):
        return [2**53 + int(text == "preferred by reranker") for text in documents]


async def reproduce(folder):
    async with vm.MemoryStore(folder / "memory.db", Embedder()) as store:
        first = await store.remember("nearest by vector")
        second = await store.remember("preferred by reranker")
        reranker = Reranker()
        scores = await reranker.rerank("query", [first.text, second.text])
        print("Reranker supplied:", scores)
        print("Expected: preferred by reranker, with hit counts (0, 1)")
        [hit] = await store.recall("query", k=1, reranker=reranker)
        counts = ((await store.get(first.memory_id))["hits"], (await store.get(second.memory_id))["hits"])
        print(f"Got: {hit.text}, score {hit.score}, hit counts {counts}")
        return hit.id != second.memory_id or counts != (0, 1)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
