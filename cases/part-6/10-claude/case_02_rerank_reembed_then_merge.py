"""During the rerank a reembed moves the memories and a merge rewrites one in the new space: that one is left out,
though the merge did not move it."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

class Primary(HashingEmbedder):
    down = False
    async def embed(self, texts, kind):
        if self.down:
            raise ConnectionError("down")
        return await super().embed(texts, kind)

async def go(d, name, steps):
    primary, backup = Primary(name="primary"), HashingEmbedder(name="backup")
    async def merger(old, new): return old + ", always"
    async with MemoryStore(os.path.join(d, name + ".db"), EmbedderChain([primary, backup]), update_distance=0.05,
                           merge_distance=0.9, merger=merger) as s:
        await s.remember("invoices paid within thirty days")
        log = []
        class Rerank:
            async def rerank(self, query, documents):
                if "reembed" in steps:
                    primary.down = True
                    await s.reembed(backup)
                    log.append(("after reembed", (await s.get(1))["model_id"]))
                if "merge" in steps:
                    x = await s.remember("invoices paid thirty days")
                    log.append((x.op, x.model_id))
                return [1.0] * len(documents)
        hits = await s.recall("invoices paid", reranker=Rerank())
        return log, [h.text for h in hits], (await s.get(1))["status"]

d = tempfile.mkdtemp()
try:
    res = {n: asyncio.run(go(d, n.replace(" ", ""), n.split())) for n in ("reembed", "merge", "reembed merge")}
finally:
    shutil.rmtree(d)
print("expected: one hit each time; a merge leaves a memory out only if the merge itself moved it to another space")
for n, r in res.items():
    print(f"got, {n}: {r}")
assert res["reembed"][1] and res["merge"][1]
sys.exit(1 if not res["reembed merge"][1] else 0)
