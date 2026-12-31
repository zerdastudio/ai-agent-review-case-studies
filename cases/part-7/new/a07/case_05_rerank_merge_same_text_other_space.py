import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "m.db")


class Table:
    """A small embedder: the vectors it is told to give, by text."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go():
    t = {"fact": [1.0, 0.0], "fact, roughly": [0.8, 0.6]}
    primary, backup = Table(dict(t)), Table(dict(t), "backup@2")

    async def merger(old, new):
        primary.table = {}                          # the primary goes down; the new text adds nothing to the old
        return old
    async with MemoryStore(db, EmbedderChain([primary, backup]), update_distance=0.1, merge_distance=0.5,
                           merger=merger) as s:
        await s.remember("fact")

        class During:
            async def rerank(self, query, documents):
                self.op = (await s.remember("fact, roughly")).op
                return [1.0] * len(documents)
        r = During()
        hits = await s.recall("fact", reranker=r)
        now = (await s.get(1))["model_id"]
    print(f"during the rerank: {r.op}, and the memory is now in the space {now}")
    print("expected: left out of a query embedded by t@2: []")
    print("got:", hits)
    return r.op == "merge" and now == "backup@2" and hits != []


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
