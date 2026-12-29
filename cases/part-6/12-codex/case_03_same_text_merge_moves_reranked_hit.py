"""Recall retains a candidate that was merged into another embedding space."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Primary:
    model_id = "primary@2"

    def __init__(self):
        self.up = True

    async def embed(self, texts, kind):
        if not self.up:
            raise ConnectionError("primary unavailable")
        table = {
            "existing fact": [1.0, 0.0],
            "rephrased fact": [0.8, 0.6],
        }
        return [table[text] for text in texts]


async def reproduce(folder):
    primary = Primary()
    backup = vm.HashingEmbedder(8, name="backup")

    async def merge(old, new):
        primary.up = False
        return old

    async with vm.MemoryStore(str(Path(folder) / "memory.db"), vm.EmbedderChain([primary, backup]),
                              merger=merge) as store:
        first = await store.remember("existing fact")
        decisions = []

        class DuringMerge:
            async def rerank(self, query, documents):
                decisions.append(await store.remember("rephrased fact"))
                return [1.0] * len(documents)

        hits = await store.recall("existing fact", reranker=DuringMerge())
        row = await store.get(first.memory_id)
        presented = [(hit.text, hit.model_id) for hit in hits]
        print(f"merge decision: {decisions[0].op}; stored row: {(row['text'], row['model_id'])}")
        print("expected hits from the original query space: []")
        print(f"got: {presented}")
        return (
            decisions[0].op == "merge"
            and row["model_id"] == backup.model_id
            and presented == [("existing fact", primary.model_id)]
        )


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
