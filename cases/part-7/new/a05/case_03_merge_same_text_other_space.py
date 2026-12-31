"""recall keeps a memory that a merge moved to another space during the rerank, when the merged text is the old one."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate

class Table:
    """A small embedder that answers from a table; with an empty table it is down."""
    def __init__(self, table, model_id):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, (1.0 - c * c) ** 0.5]

async def main(path):
    table = {"base": [1.0, 0.0], "similar": at(0.2)}
    primary, backup = Table(table, "primary@2"), Table({"base": [0.0, 1.0]}, "backup@2")
    async def merger(old, new):
        primary.table = {}          # the primary goes down while the merger works
        return old                  # "the new text adds nothing"
    async with MemoryStore(path, EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("base")
        class During:
            async def rerank(self, query, documents):
                print("meanwhile:", (await s.remember("similar")).op)
                return [1.0] * len(documents)
        hits = await s.recall("base", reranker=During())
        row = await s.get(1)
        print("in the file now: model_id =", row["model_id"])
        print("expected: [] (the merge moved it to another space: left out)")
        print("got:     ", hits)
        return row["model_id"] == "backup@2" and bool(hits)

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
