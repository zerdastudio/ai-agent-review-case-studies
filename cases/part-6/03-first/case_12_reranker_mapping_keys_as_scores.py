import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


class ByIndex:
    async def rerank(self, query, documents):
        return {i: s for i, s in enumerate([0.9, 0.5, 0.1])}      # index -> score: the first is the best


async def go():
    t = Table({"best": [1.0, 0.0], "middle": [0.0, 1.0], "worst": [-1.0, 0.0]})
    async with MemoryStore(os.path.join(TMP, "m.db"), t) as s:
        for x in t.table:
            await s.remember(x)
        try:
            return [(h.text, h.score) for h in await s.recall("best", k=1, reranker=ByIndex())]
        except (ValueError, TypeError) as e:
            return e

got = asyncio.run(go())
print("expected: [('best', 0.9)], or an error: a mapping is not a list of scores")
print("got:     ", got)
finish(got == [("worst", 2.0)])
