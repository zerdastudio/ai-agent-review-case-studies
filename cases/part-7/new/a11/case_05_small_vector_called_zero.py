"""A finite, non-zero vector (also in float32) is refused as one of zeros."""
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
    import numpy as np
    v = [3e-25, 4e-25]
    kept = np.asarray(v, dtype=np.float32)
    print("in float32 the vector is", kept, "all non-zero:", bool((kept != 0).all()))
    async with MemoryStore(os.path.join(folder, "m.db"), Table({"tiny": v}, "t@2")) as s:
        try:
            d = await s.remember("tiny")
            print("expected add, got", d.op)
            return False
        except EmbeddingError as e:
            print("expected the memory to be added, got EmbeddingError:", e)
            return bool((kept != 0).all())


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
