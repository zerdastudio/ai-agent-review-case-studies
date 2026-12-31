"""A vector the chain accepts cannot be stored when numpy is told to raise: the float32 cast in _unit is unguarded."""
import asyncio, os, shutil, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
import numpy as np
from vector_memory import MemoryStore, HashingEmbedder, EmbedderChain


class Tiny:
    model_id = "tiny@2"
    async def embed(self, texts, kind):
        return [[1.0, 1e-42] for _ in texts]      # finite, length 1: a valid vector


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([Tiny(), HashingEmbedder(8)])) as store:
        with np.errstate(all="raise"):
            await store.chain.embed(["hello"])    # the chain accepts it
            print("the chain accepts the vector")
            try:
                return (await store.remember("hello")).op
            except Exception as e:
                return e

folder = tempfile.mkdtemp()
try:
    got = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("expected: 'add' (whatever numpy is told to raise)")
print("got:     ", repr(got))
sys.exit(0 if got == "add" else 1)
