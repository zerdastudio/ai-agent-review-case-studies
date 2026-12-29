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


class Count:
    async def rerank(self, query, documents):
        self.seen = list(documents)
        return [float(d == "far") for d in documents]      # it prefers the farthest one


async def go():
    t = Table({"near": [1.0, 0.0], "mid": [0.0, 1.0], "far": [-1.0, 0.0]})
    out = {}
    async with MemoryStore(os.path.join(TMP, "m.db"), t) as s:
        for x in t.table:
            await s.remember(x)
        for c in (1, 0, -1):
            r = Count()
            hits = await s.recall("near", k=1, reranker=r, candidates=c)
            out[c] = (len(r.seen), hits[0].text)
    return out

out = asyncio.run(go())
print("expected: with k=1, candidates 1, 0 and -1 all give the reranker 1 document (raised to k), hit 'near'")
print("got:      candidates -> (documents reranked, hit):", out)
finish(out[1] == out[-1] == (1, "near") and out[0] != out[1])
