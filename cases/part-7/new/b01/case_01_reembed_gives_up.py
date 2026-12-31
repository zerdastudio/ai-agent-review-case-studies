import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import *


class Picky:
    """Answers every text but the ones it refuses (as a provider's content filter does). Never down."""
    model_id = "new@8"
    inner = HashingEmbedder(8)

    async def embed(self, texts, kind):
        if any("refused" in t for t in texts):
            raise RuntimeError("content refused")
        return [[1.0] + [0.0] * 7 for _ in texts]


async def one(path, seed):
    """60 refused texts, then 3 good ones: the embedder is up, and the good ones have to be moved."""
    async with MemoryStore(path, HashingEmbedder(), update_distance=0.0, merge_distance=1e-9) as s:
        for i in range(60):
            await s.remember(f"refused number{i}")
        for i in range(3):
            await s.remember(f"good number{i}")
        random.seed(seed)                      # reembed draws the texts of its check with `random`
        try:
            await s.reembed(Picky())
        except EmbeddingError as e:
            said = str(e)[:75]
        return (await s.stats())["by_model"].get("new@8", 0), said


async def main(path):
    print("expected, whatever is drawn: 3 memories moved, 60 of 63 left (the refused ones)")
    moved = []
    for seed in range(8):
        n, said = await one(f"{path}{seed}", seed)
        moved.append(n)
        print(f"got, seed {seed}: {n} moved; {said}")
    return any(n != 3 for n in moved)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(asyncio.wait_for(main(os.path.join(folder, "m.db")), 20))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
