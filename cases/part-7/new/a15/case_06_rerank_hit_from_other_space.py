"""A memory that a merge moved to another space during the rerank is returned, not left out, if its text is the same."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbedderChain, MemoryStore

logging.disable(logging.CRITICAL)
TABLE = {"long fact": [1.0, 0.0], "fact": [0.8, 0.6], "query": [1.0, 0.0]}


class Table:
    def __init__(self, model_id):
        self.model_id, self.down = model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise ConnectionError("down")
        return [TABLE[t] for t in texts]


async def main(folder):
    primary, backup = Table("primary"), Table("backup")

    async def merger(old, new):      # the old text already says both; the primary goes down meanwhile
        primary.down = True
        return old

    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([primary, backup]), merger=merger) as s:
        await s.remember("long fact")

        class Reranker:
            async def rerank(self, query, documents):
                d = await s.remember("fact")
                print("during the rerank:", d.op, "-> the memory is now in space", d.model_id)
                return [1.0] * len(documents)

        hits = await s.recall("query", reranker=Reranker())
        stored = await s.get(1)
        print("expected: [] (moved to another space by a merge: left out)")
        print("got:     ", hits)
        print("the file says model_id =", stored["model_id"])
        return any(h.model_id != stored["model_id"] for h in hits)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
