"""reembed gives up on an embedder that works, when 8 texts drawn at random are all among the refused ones."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
REFUSED, GOOD = 60, 20


class Limited(HashingEmbedder):
    """A provider with a length limit: it refuses the long texts, and answers every other one, always."""
    async def embed(self, texts, kind):
        if any(len(t) > 200 for t in texts):
            raise RuntimeError("text too long")
        return await super().embed(texts, kind)


async def one(folder, seed):
    async with MemoryStore(os.path.join(folder, f"{seed}.db"), HashingEmbedder(64, name="old"),
                           update_distance=0.0, merge_distance=1e-9) as s:
        for i in range(REFUSED):
            await s.remember(f"long{i} " + "word " * 50)
        for i in range(GOOD):
            await s.remember(f"short{i} fact{i}")
        random.seed(seed)
        try:
            await s.reembed(Limited(64, name="new"))
        except EmbeddingError:
            pass
        return (await s.stats())["by_model"].get("new@64", 0)

folder = tempfile.mkdtemp()
try:
    moved = [asyncio.run(one(folder, seed)) for seed in range(20)]
finally:
    shutil.rmtree(folder)
print(f"{REFUSED} memories the new embedder refuses, {GOOD} it always answers; 20 runs of reembed")
print(f"expected: {GOOD} moved in every run")
print(f"got:      {moved}")
sys.exit(any(m != GOOD for m in moved))
