"""A same-text merge moves a hit out of the queried space during reranking."""
import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, MemoryStore


class FixedEmbedder:
    def __init__(self, stamp):
        self.model_id = stamp
        self.online = True
        self.vectors = {
            "Payment is due in thirty days.": [1.0, 0.0],
            "Invoices are payable within a month.": [0.8, 0.6],
        }

    async def embed(self, texts, kind):
        if not self.online:
            raise ConnectionError("provider went offline")
        return [self.vectors[text] for text in texts]


class MergeDuringRerank:
    def __init__(self, store):
        self.store = store
        self.decision = None

    async def rerank(self, query, documents):
        self.decision = await self.store.remember("Invoices are payable within a month.")
        return [1.0] * len(documents)


async def run(folder):
    primary = FixedEmbedder("primary@2")
    backup = FixedEmbedder("backup@2")
    fact = "Payment is due in thirty days."

    async def merge(old, new):
        primary.online = False
        return old  # The existing wording already covers the incoming fact.

    chain = EmbedderChain([primary, backup])
    async with MemoryStore(folder / "memory.db", chain, merger=merge) as store:
        first = await store.remember(fact)
        reranker = MergeDuringRerank(store)
        hits = await store.recall(fact, reranker=reranker)
        row = await store.get(first.memory_id)
        print("Expected: merge moves the unchanged wording to backup@2; recall returns [] and counts zero uses")
        print(f"Got: {reranker.decision.op} to {row['model_id']}; "
              f"hits {[(h.id, h.model_id) for h in hits]}; stored uses {row['hits']}")
        return int(reranker.decision.op == "merge" and row["text"] == fact and row["model_id"] == backup.model_id
                   and any(h.id == first.memory_id for h in hits) and row["hits"] == 1)


if __name__ == "__main__":
    logging.getLogger("vector_memory").disabled = True
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
