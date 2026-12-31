"""A vector the chain has accepted must be stored whatever numpy is told to raise: here one tiny component stops it."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore

class Tiny:
    model_id = "tiny@2"
    async def embed(self, texts, kind):
        return [[1.0, 1e-42] for _ in texts]     # finite, not zero: an ordinary direction

async def go(d, err):
    chain = EmbedderChain([Tiny()])
    async with MemoryStore(os.path.join(d, err + ".db"), chain) as s:
        with np.errstate(all=err):
            vectors, stamp = await chain.embed(["a fact"])       # the chain accepts it
            print(f"numpy errors={err}: the chain accepts {vectors[0]} from {stamp}")
            try:
                got = (await s.remember("a fact")).op
            except Exception as e:
                got = repr(e)
        return got, (await s.stats())["active"]

d = tempfile.mkdtemp()
try:
    normal, strict = asyncio.run(go(d, "ignore")), asyncio.run(go(d, "raise"))
finally:
    shutil.rmtree(d)
print("expected, as with numpy's errors ignored:", normal)
print("got with np.errstate(all='raise'):", strict)
sys.exit(1 if normal == ("add", 1) and strict != normal else 0)
