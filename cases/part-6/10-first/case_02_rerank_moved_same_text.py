import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)

from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

class Primary(HashingEmbedder):
    down = False
    async def embed(self, texts, kind):
        if self.down:
            raise ConnectionError("down")
        return await super().embed(texts, kind)

async def go(d, merged_text):
    primary = Primary(name="primary")
    async def merger(old, new):
        primary.down = True            # the provider goes down before the merged text is embedded
        return merged_text or old      # None: the old text already says it all
    async with MemoryStore(os.path.join(d, "m.db"), EmbedderChain([primary, HashingEmbedder(name="backup")]),
                           update_distance=0.05, merge_distance=0.9, merger=merger) as s:
        await s.remember("invoices paid within thirty days")
        class Rerank:
            async def rerank(self, query, documents):
                self.decision = await s.remember("invoices paid thirty days")
                return [1.0] * len(documents)
        r = Rerank()
        hits = await s.recall("invoices paid", reranker=r)
        return r.decision, hits, await s.get(1)

res = []
for text in ("invoices are paid within thirty days, always", None):
    d = tempfile.mkdtemp()
    try:
        res.append(asyncio.run(go(d, text)))
    finally:
        shutil.rmtree(d)
print("expected: a merge that moves the memory to another space during the rerank leaves it out of the hits: [] and []")
for decision, hits, row in res:
    print(f"got: op={decision.op}, now in the file under {row['model_id']}; hits={hits}")
assert all(x[0].op == "merge" and x[2]["model_id"].startswith("backup") for x in res)
sys.exit(1 if res[1][1] else 0)
