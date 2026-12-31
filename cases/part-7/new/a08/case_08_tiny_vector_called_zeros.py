import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore
logging.disable(logging.CRITICAL)


class Fixed:
    def __init__(self, model_id, table):
        self.model_id, self.table = model_id, table

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(folder):
    tiny = [3e-24, 4e-24]                          # same direction as plain, finite, not zero in float32
    print("as the store keeps it, float32:", np.asarray(tiny, dtype=np.float32), "(no zeros)")
    main = Fixed("main@2", {"plain": [0.6, 0.8], "tiny": tiny, "tiny, ten times longer": [3e-23, 4e-23]})
    backup = Fixed("backup@2", {t: [0.0, 1.0] for t in main.table})
    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([main, backup])) as s:
        await s.remember("plain")
        d = await s.remember("tiny, ten times longer")
        print("control, 3e-23 / 4e-23:", d.op, d.model_id)
        d = await s.remember("tiny")
        s.chain = EmbedderChain([main])
        try:
            alone = (await s.remember("tiny")).op
        except EmbeddingError as e:
            alone = f"EmbeddingError: {e}"
        spaces = (await s.stats())["by_model"]
    print("expected: the primary's finite vector wins: update under main@2, one space; without a backup, update")
    print(f"got:      {d.op} under {d.model_id}, spaces {spaces}; without a backup, {alone}")
    return d.model_id != "main@2" or alone != "update"

if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
