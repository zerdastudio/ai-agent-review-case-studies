"""A memory that a merge moved to another space during the rerank comes back if the merged text is the old one."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(path):
    primary = Table({"base": [1.0, 0.0], "similar": [0.8, 0.6]}, "primary@2")
    backup = Table({"base": [0.0, 1.0]}, "backup@2")

    async def merger(old, new):
        primary.table = {}             # the primary goes down while the LLM works
        return old                     # "the old text already says it all"
    async with MemoryStore(path, EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("base")

        class Slow:
            async def rerank(self, query, documents):
                d = await s.remember("similar")
                assert (d.op, d.model_id) == ("merge", "backup@2"), d
                return [1.0] * len(documents)
        hits = await s.recall("base", reranker=Slow())
        now = await s.get(1)
    print(f"in the file memory 1 is now in the space {now['model_id']}")
    print("expected: [] (moved by a merge to another space: left out)")
    print(f"got:      {hits}")
    return bool(hits)


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
