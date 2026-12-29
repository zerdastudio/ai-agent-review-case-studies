"""Converting reranker scores to floats before ordering can select the wrong hit."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Endpoint:
    model_id = "table@2"

    async def embed(self, texts, kind):
        table = {"near": [1.0, 0.0], "far": [0.0, 1.0]}
        return [table[text] for text in texts]


class IntegerReranker:
    def __init__(self):
        self.scores = {"near": 2**53, "far": 2**53 + 1}

    async def rerank(self, query, documents):
        return [self.scores[text] for text in documents]


async def reproduce(folder):
    reranker = IntegerReranker()
    async with vm.MemoryStore(str(Path(folder) / "memory.db"), Endpoint()) as store:
        for text in ("near", "far"):
            await store.remember(text)
        [hit] = await store.recall("near", k=1, reranker=reranker)
        [both_near, both_far] = await store.recall("near", k=2, reranker=reranker)

    print(f"reranker scores: {reranker.scores}")
    print("expected highest-scored hit: 'far'")
    print(f"got: {hit.text!r}; scores after coercion: {both_near.score!r}, {both_far.score!r}")
    return hit.text == "near" and both_near.score == both_far.score


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
