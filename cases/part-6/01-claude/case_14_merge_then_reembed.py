"""During the rerank a merge rewrites a memory in its own space, then a reembed moves the store. The merge did not move
the memory, so it must come back with its new text; it is left out. Merge alone, or reembed alone, brings it back."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore

OLD, NEW = "The client pays invoices within 30 days", "The client pays invoices within 30 days by transfer"


async def merger(old, new):
    return new


async def go(path, merge, move):
    async with MemoryStore(path, HashingEmbedder(), update_distance=0.01, merge_distance=0.6, merger=merger) as s:
        await s.remember(OLD)
        info = []

        class During:
            async def rerank(self, query, documents):
                if merge:
                    d = await s.remember(NEW)
                    info.append((d.op, d.model_id))
                if move:
                    await s.reembed(HashingEmbedder(128, name="new"))
                return [1.0] * len(documents)
        hits = await s.recall("client invoices", reranker=During())
        return info, [h.text for h in hits], (await s.get(1))["status"]

tmp = tempfile.mkdtemp()
try:
    out = {(m, r): asyncio.run(go(os.path.join(tmp, f"{m}{r}.db"), m, r))
           for m, r in ((True, False), (False, True), (True, True))}
finally:
    shutil.rmtree(tmp)
for (m, r), (info, texts, status) in out.items():
    print(f"merge={m} reembed={r}: decision {info}, memory {status}; expected {[NEW if m else OLD]}, got {texts}")
assert out[True, True][0] == [("merge", "hashing-bow@256")]      # the merge kept it in its space
sys.exit(1 if out[True, True][1] != [NEW] else 0)
