"""A memory a merge moved to another space during the rerank is returned, when the merger kept the old text."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

OLD, NEW = "client pays invoices within thirty days", "client pays invoices within thirty days usually"
class Primary(HashingEmbedder):
    down = False
    async def embed(self, texts, kind):
        if self.down: raise ConnectionError("provider unreachable")
        return await super().embed(texts, kind)

async def run(tmp, merged_text):
    primary = Primary(256, name="primary")
    async def merger(old, new):
        primary.down = True                      # the provider fails between the two calls
        return merged_text
    async with MemoryStore(os.path.join(tmp, f"{len(merged_text)}.db"),
                           EmbedderChain([primary, HashingEmbedder(256, name="backup")]),
                           update_distance=0.01, merge_distance=0.6, merger=merger) as m:
        await m.remember(OLD)
        class R:
            async def rerank(self, query, docs):
                print("  during the rerank:", (await m.remember(NEW)).op)
                return [1.0] * len(docs)
        hits = await m.recall(OLD, reranker=R())
        return hits, await m.get(1)

async def main(tmp):
    print("merger returns another text:"); control, _ = await run(tmp, NEW)
    print("  recall ->", control)
    print("merger returns the old text (the new one adds nothing):"); hits, row = await run(tmp, OLD)
    print("  the file says:", row["model_id"])
    print("  expected: [] (left out, as above)")
    print("  got     :", [(h.id, h.model_id) for h in hits])
    return control == [] and any(h.model_id != row["model_id"] for h in hits)
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
