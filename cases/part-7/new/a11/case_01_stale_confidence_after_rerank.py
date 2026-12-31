"""A memory reinforced while the reranker works comes back with its old confidence."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import calibrate as _calibrate_fn


class Table:
    """A small embedder: text -> vector, from a table."""
    def __init__(self, table, model_id):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def case(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(), reinforce=0.2) as s:
        await s.remember("alpha beta gamma")

        class Slow:
            async def rerank(self, query, documents):
                d = await s.remember("alpha beta gamma")     # another task says the same fact again
                assert d.op == UPDATE
                return [1.0] * len(documents)
        [hit] = await s.recall("alpha beta gamma", reranker=Slow())
        stored = (await s.get(hit.id))["confidence"]
    print(f"expected hit.confidence == {stored} (what is in the file), got {hit.confidence}")
    return hit.confidence != stored


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
