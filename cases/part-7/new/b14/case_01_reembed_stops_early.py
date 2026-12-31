"""Texts that the embedder refuses stop a reembed, though the embedder answers all the others."""
import asyncio, os, random, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbeddingError, MemoryStore
logging.disable(logging.CRITICAL)


class Old:
    model_id = "old"
    async def embed(self, texts, kind):
        return [[1.0, float(t.split()[1]) + 1] for t in texts]


class New:
    """Healthy: refuses only the texts that begin with 'long' (as a model with a shorter input limit does)."""
    model_id = "new"
    async def embed(self, texts, kind):
        if any(t.startswith("long") for t in texts):
            raise RuntimeError("input too long")
        return [[1.0, 0.5, 0.2] for _ in texts]

LONG, SHORT = 200, 5


async def main(folder):
    s = MemoryStore(os.path.join(folder, "m.db"), Old(), update_distance=0, merge_distance=1e-12)
    for i in range(LONG):
        await s.remember(f"long {i}")
    for i in range(LONG, LONG + SHORT):
        await s.remember(f"short {i}")
    try:
        await s.reembed(New(), batch=1)
    except EmbeddingError as e:
        print("error:", str(e)[:160])
    moved = (await s.stats())["by_model"].get("new", 0)
    await s.close()
    return moved

worst = SHORT
for seed in range(6):        # the library draws its samples at random: a few runs, each with its own seed
    random.seed(seed)
    folder = tempfile.mkdtemp()
    try:
        moved = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder)
    print(f"seed {seed}: expected {SHORT} accepted texts moved, got {moved}")
    worst = min(worst, moved)
sys.exit(1 if worst < SHORT else 0)
