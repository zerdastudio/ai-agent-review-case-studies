"""A raw buffer (memoryview) is taken for a vector: its bytes are stored as if they were the numbers."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.disable(logging.CRITICAL)


class CachedPrimary:
    """Hands over the float32 vector as the raw buffer a database driver gives for a binary column."""
    model_id = "cached@256"

    def __init__(self, wrap):
        self.wrap = wrap

    async def embed(self, texts, kind):
        vectors = await HashingEmbedder().embed(texts, kind)
        return [self.wrap(np.asarray(v, dtype=np.float32).tobytes()) for v in vectors]


async def stamp(folder, wrap):
    chain = EmbedderChain([CachedPrimary(wrap), HashingEmbedder(name="backup")])
    async with MemoryStore(os.path.join(folder, wrap.__name__ + ".db"), chain) as store:
        d = await store.remember("Deploys are frozen on Fridays")
        size = await store._db(lambda c: c.execute("SELECT dims FROM memories").fetchone()[0])
    return d.model_id, size


async def main(folder):
    got = {w.__name__: await stamp(folder, w) for w in (bytes, bytearray, memoryview)}
    print("expected for all three: ('backup@256', 256), a buffer of bytes is not a list of numbers")
    for name, result in got.items():
        print(f"got {name}: {result}")
    return got["bytes"] == got["bytearray"] == ("backup@256", 256) != got["memoryview"]


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
