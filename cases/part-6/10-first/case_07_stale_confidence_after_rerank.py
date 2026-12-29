import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore

async def go(d, new_text):
    async def merger(old, new): return old + " and new"
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder(), update_distance=0.05, merge_distance=0.9,
                           reinforce=0.3, merger=merger) as s:
        await s.remember("invoices paid within thirty days")
        class Rerank:
            async def rerank(self, query, documents):
                self.ops = [(await s.remember(t)).op for t in new_text]
                return [1.0] * len(documents)
        r = Rerank()
        [hit] = await s.recall("invoices paid", reranker=r)
        return r.ops, hit.confidence, (await s.get(1))["confidence"]

same = "invoices paid within thirty days"
res = []
for texts in ([same, "invoices paid thirty days"], [same]):
    d = tempfile.mkdtemp()
    try:
        res.append(asyncio.run(go(d, texts)))
    finally:
        shutil.rmtree(d)
print("expected: the hit has the confidence the memory has in the file when recall returns")
for ops, hit, file in res:
    print(f"got: during the rerank {ops}; hit.confidence={hit}, in the file {file}")
sys.exit(1 if res[1][1] != res[1][2] else 0)
