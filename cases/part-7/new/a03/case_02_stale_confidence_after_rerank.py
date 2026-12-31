"""A memory reinforced while the reranker works must come back with the confidence it has in the file."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

async def go(path):
    async with MemoryStore(path, HashingEmbedder(), reinforce=0.3) as s:
        await s.remember("client pays invoices monthly")
        class During:
            async def rerank(self, query, documents):
                print("during the rerank:", (await s.remember("client pays invoices monthly")).op)
                return [1.0] * len(documents)
        [hit] = await s.recall("client pays invoices", reranker=During())
        row = await s.get(1)
        print("expected confidence (in the file):", row["confidence"])
        print("got in the hit:                   ", hit.confidence)
        return hit.confidence != row["confidence"]

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
