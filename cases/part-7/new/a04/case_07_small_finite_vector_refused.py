import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import EmbeddingError, MemoryStore


class Tiny:
    model_id = "tiny@2"

    async def embed(self, texts, kind):
        return [[3e-24, 4e-24] for _ in texts]


async def go(folder):
    print("the vector in float32:", np.array([3e-24, 4e-24], dtype=np.float32), "(finite, not zero)")
    print("expected: remember stores it, as it does with [3e-23, 4e-23]")
    async with MemoryStore(os.path.join(folder, "m.db"), Tiny()) as s:
        try:
            print("got:", (await s.remember("a fact")).op)
            return 0
        except EmbeddingError as e:
            print("got: EmbeddingError:", e)
            return 1


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
