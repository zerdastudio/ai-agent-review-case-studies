"""With numpy set to raise, a vector that the chain accepted makes remember and reembed raise FloatingPointError."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore


class Tiny:
    """Finite numbers, one of them below the smallest float32."""
    model_id = "tiny@3"
    async def embed(self, texts, kind):
        return [[1.0, 0.5, 1e-50] for _ in texts]


async def go(tmp):
    got = {}
    with np.errstate(all="raise"):
        _, stamp = await EmbedderChain([Tiny()]).embed(["a fact"])
        print(f"the chain accepts the vector, and stamps it {stamp}")
        async with MemoryStore(os.path.join(tmp, "a.db"), Tiny()) as s:
            try:
                got["remember"] = (await s.remember("a fact")).op
            except Exception as e:
                got["remember"] = e
        async with MemoryStore(os.path.join(tmp, "b.db"), HashingEmbedder()) as s:
            await s.remember("a fact")
            try:
                got["reembed"] = await s.reembed(Tiny())
            except Exception as e:
                got["reembed"] = e
    print("expected: remember 'add', reembed 1 (or the errors they promise: EmbeddingError, ValueError)")
    print(f"got: {got}")
    return any(isinstance(v, Exception) and not isinstance(v, (EmbeddingError, ValueError)) for v in got.values())

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(1 if bad else 0)
