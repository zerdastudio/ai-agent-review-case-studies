"""A merge that keeps the text but moves the memory to another space during the rerank must leave it out."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

class Table:
    def __init__(self, model_id): self.model_id, self.down = model_id, False
    async def embed(self, texts, kind):
        if self.down: raise OSError("provider down")
        return [{"base": [1.0, 0.0], "similar": [0.8, 0.6]}[t] for t in texts]

async def run(path, merged_text):
    primary, backup = Table("primary@2"), Table("backup@2")
    async def merger(old, new):
        primary.down = True          # the primary goes down: the backup embeds the merged text
        return merged_text
    async with MemoryStore(path, EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("base")
        class During:
            async def rerank(self, query, documents):
                print("  during the rerank:", await s.remember("similar"))
                return [1.0] * len(documents)
        hits = await s.recall("base", reranker=During())
        return hits, await s.get(1)

async def go(path):
    print("control: the merger returns a new text")
    hits, _ = await run(path + "0", "similar")
    print("  hits:", hits)
    print("the merger returns the old text (nothing to add)")
    hits, row = await run(path, "base")
    print("  expected: [] (the merge moved memory 1 to", row["model_id"] + ")")
    print("  got:     ", hits)
    return bool(hits) and row["model_id"] == "backup@2"

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
