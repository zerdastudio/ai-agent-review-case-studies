"""Forgetting a forgotten memory writes its text to the history a second time."""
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
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        d = await s.remember("alpha beta gamma")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id)                    # a retry
        rows = await s.history(d.memory_id)
    got = [(r["text"], r["reason"]) for r in rows]
    print("the memory had one text, so expected 1 entry; got", len(got), got)
    return len(got) != 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
