"""candidates=0 is not raised to k: it becomes 3k."""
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
    seen = {}
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for w in ("one", "two", "three", "four", "five", "seven"):
            await s.remember(f"{w}{w} {w}")

        class Count:
            async def rerank(self, query, documents):
                seen[n] = len(documents)
                return [float(i) for i in range(len(documents))]   # prefers the farthest
        answers = {}
        for n in (0, 1, 2):
            answers[n] = [h.text for h in await s.recall("one", k=2, reranker=Count(), candidates=n)]
    print("k=2; expected 2 documents reranked for candidates=0, 1 and 2; got", seen)
    print("answers:", answers)
    return seen[1] == seen[2] == 2 and seen[0] != 2


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
