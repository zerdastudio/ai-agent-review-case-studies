"""With numpy told to raise, a vector the chain has accepted must be stored."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore

class Tiny:
    model_id = "tiny@3"
    async def embed(self, texts, kind):
        return [[1.0, 0.5, 1e-42] for _ in texts]    # one component below float32's normal range

async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), Tiny()) as s:
        await EmbedderChain([Tiny()]).embed(["a fact"])     # the chain accepts it
        try:
            return await s.remember("a fact"), (await s.stats())["active"]
        except Exception as e:
            return e, (await s.stats())["active"]

folder = tempfile.mkdtemp()
try:
    with np.errstate(all="raise"):
        out, n = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("expected: a Decision (add), 1 active memory")
print(f"got:      {out!r}, {n} active")
sys.exit(1 if isinstance(out, Exception) else 0)
