import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table, and fails for a text it does not know."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go():
    texts = ["first", "refused", "third", "fourth"]
    old = Table({t: [1.0, float(i)] for i, t in enumerate(texts)}, "old@2")
    new = Table({t: [float(i), 1.0] for i, t in enumerate(texts) if t != "refused"}, "new@2")   # e.g. too long for it
    async with MemoryStore(os.path.join(TMP, "m.db"), old, update_distance=0.0, merge_distance=1e-9) as s:
        for t in texts:
            await s.remember(t)
        seen = []
        for _ in range(5):
            try:
                await s.reembed(new, batch=1)
            except EmbeddingError:
                pass
            seen.append((await s.stats())["by_model"])
        s.chain = EmbedderChain([Table({"third": [2.0, 1.0]}, "new@2")])
        return seen, [h.text for h in await s.recall("third")]

seen, hits = asyncio.run(go())
print("expected: run again, reembed moves every memory the new model accepts: {'new@2': 3, 'old@2': 1}")
print("got:      after each of 5 runs:", seen)
print("          recall('third') with the new model:", hits)
finish(seen[-1] == seen[0] and seen[-1].get("old@2", 0) > 1 and "third" not in hits)
