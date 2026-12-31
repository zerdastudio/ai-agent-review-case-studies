import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# A merge during the rerank moves the memory to another space but leaves its text unchanged.
def main(folder):
    vecs = {"base": [1.0, 0.0], "similar": at(0.2)}
    primary, backup = Fixed(vecs), Fixed(vecs, "backup@2")
    async def merger(old, new):
        primary.table = {}          # the primary goes down while the merger works
        return old                  # "the old text already says it"
    async def go():
        async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([primary, backup]), merger=merger) as s:
            await s.remember("base")
            class R:
                async def rerank(self, query, documents):
                    print("during the rerank:", (await s.remember("similar")).op)
                    return [1.0] * len(documents)
            hits = await s.recall("base", reranker=R())
            return hits, await s.get(1)
    hits, row = asyncio.run(go())
    print("in the file: model_id =", row["model_id"])
    print("expected: [] (the merge moved the memory out of the query's space)")
    print("got:     ", hits)
    return row["model_id"] == "backup@2" and bool(hits)
finish(main)
