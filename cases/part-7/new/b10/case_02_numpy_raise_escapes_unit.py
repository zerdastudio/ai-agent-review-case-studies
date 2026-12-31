"""With numpy told to raise, a vector that the chain accepts makes remember and recall raise FloatingPointError."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore


class Tiny:
    model_id = "tiny@3"
    async def embed(self, texts, kind):
        return [[3.0, 4.0, 1e-42] for _ in texts]   # an ordinary vector with one component close to zero


async def main(folder):
    bad = False
    with np.errstate(all="raise"):
        await EmbedderChain([Tiny()]).embed(["a fact"])
        print("the chain accepts the vector")
        async with MemoryStore(os.path.join(folder, "m.db"), Tiny()) as s:
            for name, call in (("remember", s.remember), ("recall", s.recall)):
                print(f"expected: {name} answers (or raises ValueError / EmbeddingError)")
                try:
                    print("got:     ", await call("a fact"))
                except (ValueError, EmbeddingError) as e:
                    print("got:      promised error", repr(e))
                except FloatingPointError as e:
                    bad = True
                    print("got:     ", repr(e))
    return bad

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
