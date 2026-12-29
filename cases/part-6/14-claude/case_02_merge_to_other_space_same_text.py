import asyncio, logging, os, shutil, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)

class Table:
    down = False
    def __init__(self, model_id): self.model_id = model_id
    async def embed(self, texts, kind):
        if self.down: raise ConnectionError("down")
        return [{"new detail": [0.8, 0.6]}.get(t, [1.0, 0.0]) for t in texts]

async def run(path, answer):
    primary = Table("primary@2")
    async def merge(old, new):       # the LLM call; the primary goes down meanwhile
        primary.down = True
        return answer or old         # None: "the old memory already says it", a normal answer of a merger
    async with MemoryStore(path, EmbedderChain([primary, Table("backup@2")]), update_distance=0.1,
                           merge_distance=0.35, merger=merge) as s:
        await s.remember("old fact")
        class During:
            async def rerank(self, query, documents):
                d = await s.remember("new detail")
                print("  while the reranker works:", d.op, "-> memory now in", d.model_id)
                return [1.0] * len(documents)
        hits = await s.recall("q", reranker=During())
        return [(h.text, h.model_id) for h in hits], (await s.get(1))["model_id"]

async def go(tmp):
    print("merger returns a new text:")
    other, _ = await run(os.path.join(tmp, "a.db"), "old fact, new detail")
    print("  recall:", other)
    print("merger keeps the old text:")
    got, real = await run(os.path.join(tmp, "b.db"), None)
    print("expected: [] again, the merge moved the memory to another space")
    print("got     :", got, "| space of the memory in the file:", real)
    return other == [] and real == "backup@2" and got == [("old fact", "primary@2")]

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
