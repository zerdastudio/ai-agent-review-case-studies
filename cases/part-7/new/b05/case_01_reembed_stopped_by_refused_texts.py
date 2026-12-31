"""Refused texts stop a reembed although the embedder answers the others at once."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore

class Picky(HashingEmbedder):
    """Up all the time; refuses only the texts that begin with 'refused'."""
    async def embed(self, texts, kind):
        if any(t.startswith("refused") for t in texts):
            raise ValueError("content refused")
        return await super().embed(texts, kind)

async def go(folder):
    new = Picky(256, name="new")
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(), update_distance=0, merge_distance=1e-6) as s:
        for i in range(60):
            await s.remember(f"refused r{i}")
        for i in range(10):
            await s.remember(f"good g{i}")
        random.seed(1)
        try:
            await s.reembed(new)
        except EmbeddingError as e:
            print("reembed said:", str(e)[:110])
        return (await s.stats())["by_model"].get("new@256", 0)

folder = tempfile.mkdtemp()
try:
    moved = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("expected: the 10 memories the embedder accepts are moved, the 60 refused are left")
print(f"got: {moved} moved")
sys.exit(moved != 10)
