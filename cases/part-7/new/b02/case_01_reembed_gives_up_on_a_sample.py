"""reembed decides that the embedder is down from 8 random texts, and leaves behind memories it would have moved."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

LONG, SHORT = 300, 5


class Limited(HashingEmbedder):
    """A working embedder with an input limit: it refuses a question that holds a text over 60 characters."""
    async def embed(self, texts, kind):
        if any(len(t) > 60 for t in texts):
            raise ValueError("input too long")
        return await super().embed(texts, kind)


async def go(folder, seed):
    random.seed(seed)   # only makes the run repeatable: the sample is drawn with `random`
    async with MemoryStore(os.path.join(folder, f"{seed}.db"), HashingEmbedder(64, name="old"),
                           update_distance=0.0, merge_distance=1e-9) as s:
        for i in range(LONG):
            await s.remember(f"long{i} " + " ".join(f"word{i}x{j}" for j in range(12)))
        for i in range(SHORT):
            await s.remember(f"short{i} fact{i}")
        new = Limited(64, name="new")
        try:
            await s.reembed(new)
        except EmbeddingError as e:
            print("reembed raised:", str(e)[:110])
        moved = (await s.stats())["by_model"].get(new.model_id, 0)
        await new.embed([f"short{i} fact{i}" for i in range(SHORT)], "document")   # it does answer them
        print(f"expected: the {SHORT} memories the embedder accepts are moved, the {LONG} refused are named")
        print(f"got:      {moved} moved")
        return moved != SHORT

folder = tempfile.mkdtemp()
try:
    bad = sum(asyncio.run(go(folder, seed)) for seed in range(4))
    print(f"{bad} of 4 runs left behind memories that the embedder accepts")
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
