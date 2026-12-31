"""reembed: refused texts DO stop the others, when the 8 random probes all fall on refused ones."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


class Refuses(HashingEmbedder):
    """A provider that is up and answers every text, except the ones its filter refuses."""
    async def embed(self, texts, kind):
        if any(t.startswith("refused") for t in texts):
            raise RuntimeError("content refused")
        return await super().embed(texts, kind)


async def main(folder):
    stuck, runs = 0, 5
    for seed in range(runs):
        random.seed(seed)
        async with MemoryStore(os.path.join(folder, f"{seed}.db"), HashingEmbedder(name="old"),
                               update_distance=0, merge_distance=1e-9) as s:
            for i in range(100):
                await s.remember(f"refused{i} item{i}")
            good = [(await s.remember(f"good{i} fact{i}")).memory_id for i in range(3)]
            new = Refuses(name="new")
            assert await new.embed(["good0 fact0"], "document")   # the embedder does answer these
            try:
                await s.reembed(new, batch=1)
            except EmbeddingError:
                pass
            moved = [i for i in good if (await s.get(i))["model_id"] == new.model_id]
            print(f"seed {seed}: expected the 3 accepted texts moved to {new.model_id}, got {len(moved)} moved")
            stuck += len(moved) < 3
    print(f"runs that left accepted texts behind: expected 0, got {stuck} of {runs}")
    return stuck > 0

logging.disable(logging.CRITICAL)
folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
