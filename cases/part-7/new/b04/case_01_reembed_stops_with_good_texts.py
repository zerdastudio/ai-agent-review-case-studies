"""A reembed gives up although the embedder still answers: refused texts stop the others."""
import asyncio, os, random, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore

N, REFUSED = 60, 52     # facts 0-51 are refused (too long, filtered...), facts 52-59 are always answered


class Picky(HashingEmbedder):
    def __init__(self):
        super().__init__(256, name="new")
        self.answered = 0

    async def embed(self, texts, kind):
        if any(int(t.split()[1]) < REFUSED for t in texts):
            raise RuntimeError("text refused")
        return await super().embed(texts, kind)


async def go(tmp):
    stuck = []
    for seed in range(20):
        async with MemoryStore(os.path.join(tmp, f"{seed}.db"), HashingEmbedder(256, name="old"),
                               update_distance=0.0, merge_distance=0.01) as s:
            for i in range(N):
                await s.remember(f"fact {i} number{i}")
            random.seed(seed)
            try:
                await s.reembed(Picky(), batch=1)
            except EmbeddingError:
                pass
            moved = (await s.stats())["by_model"].get("new@256", 0)
            if moved != N - REFUSED:
                stuck.append((seed, moved))
    print(f"expected: every run moves the {N - REFUSED} memories the embedder accepts, and leaves the {REFUSED} refused")
    print(f"got: {len(stuck)} runs of 20 left accepted memories behind; (seed, moved): {stuck}")
    return bool(stuck)

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(1 if bad else 0)
