"""During a rerank a memory is merged in its own space, then a reembed moves every memory: the merged one is left out,
the others come back, although the merge did not move it."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


async def merger(old, new):
    return f"{old}; {new}"


async def main():
    class Rerank:
        async def rerank(self, query, documents):
            self.merge = await s.remember("apple cake")
            await s.reembed(HashingEmbedder(64))
            return [1.0] * len(documents)

    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder(), update_distance=0.05, merge_distance=0.9,
                           merger=merger) as s:
        await s.remember("apple pie")
        await s.remember("banana split")
        r = Rerank()
        hits = await s.recall("apple", reranker=r)
        return r.merge, hits, [await s.get(1), await s.get(2)]

try:
    merge, hits, rows = asyncio.run(main())
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("the merge:", merge.op, "in", merge.model_id, "| in the file:", rows)
print("expected: both memories, #1 with its new text (the merge did not move it to another space)")
print("got     :", [(h.id, h.text) for h in hits])
bad = merge.op == "merge" and merge.model_id == "hashing-bow@256" and [h.id for h in hits] == [2]
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
