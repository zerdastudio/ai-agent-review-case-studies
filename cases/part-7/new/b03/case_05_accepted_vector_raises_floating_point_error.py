"""A vector the chain accepts (one very small component) makes remember/reembed raise FloatingPointError
when the program runs numpy with np.seterr(all="raise")."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore
logging.disable(logging.CRITICAL)


class Table:
    def __init__(self, stamp, small):
        self.model_id, self.small = stamp, small

    async def embed(self, texts, kind):
        return [[1.0, 0.5, self.small if t == "beta" else 0.25] for t in texts]


async def main(folder):
    bad = False
    chain = EmbedderChain([Table("tiny@3", 1e-42)])
    vectors, _ = await chain.embed(["beta"])
    print("the chain accepts the vector:", vectors[0])
    async with MemoryStore(os.path.join(folder, "a.db"), chain) as s:
        print("expected from remember: a Decision (or an EmbeddingError)")
        try:
            print("got:", (await s.remember("beta")).op)
        except EmbeddingError as e:
            print("got: EmbeddingError", e)
        except FloatingPointError as e:
            bad = True
            print("got: FloatingPointError:", e, "| in the file:", await s.stats())
    async with MemoryStore(os.path.join(folder, "b.db"), Table("old@3", 0.25), update_distance=0,
                           merge_distance=1e-9) as s:
        for t in ("alpha", "beta", "gamma"):
            await s.remember(t)
        print("expected from reembed: 3 moved (or the others moved, and an EmbeddingError with the ids)")
        try:
            print("got:", await s.reembed(Table("tiny@3", 1e-42), batch=1), "moved")
        except EmbeddingError as e:
            print("got: EmbeddingError", e)
        except FloatingPointError as e:
            bad = True
            print("got: FloatingPointError:", e, "|", (await s.stats())["by_model"])
    return bad

folder = tempfile.mkdtemp()
before = np.seterr(all="raise")
try:
    found = asyncio.run(main(folder))
finally:
    np.seterr(**before)
    shutil.rmtree(folder)
sys.exit(1 if found else 0)
