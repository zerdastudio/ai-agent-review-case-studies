import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Primary(HashingEmbedder):
    up = True

    async def embed(self, texts, kind):
        if not self.up:
            raise ConnectionError("provider down")
        return await super().embed(texts, kind)


async def attempt(folder, merged_text):
    primary = Primary(64, name="primary")

    async def merger(old, new):
        primary.up = False                # the merged text is embedded by the backup
        return merged_text

    chain = EmbedderChain([primary, HashingEmbedder(64, name="backup")])
    async with MemoryStore(os.path.join(folder, merged_text + ".db"), chain, update_distance=0.01,
                           merge_distance=0.9, merger=merger) as s:
        await s.remember("alpha beta")

        class Slow:
            async def rerank(self, query, documents):
                assert (await s.remember("alpha gamma")).op == "merge"
                return [1.0] * len(documents)

        hits = await s.recall("alpha", reranker=Slow())
        row = await s.get(1)
        print(f"merged text {merged_text!r}: the file says space {row['model_id']}, "
              f"recall returned {[(h.text, h.model_id) for h in hits]}")
        return hits


folder = tempfile.mkdtemp()
try:
    print("expected: [] both times, the merge moved the memory to the backup's space")
    changed = asyncio.run(attempt(folder, "alpha beta gamma"))
    same = asyncio.run(attempt(folder, "alpha beta"))      # the merger judged that the new text adds nothing
    print("got:", len(changed), "hit(s) when the text changed,", len(same), "when the merger kept the old text")
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(int(bool(same)))
