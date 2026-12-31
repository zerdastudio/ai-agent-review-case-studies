"""reembed stops, and blames the embedder, while the embedder still answers: 8 texts drawn at random were all refused ones."""
import asyncio, os, shutil, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
import logging
import random
from vector_memory import MemoryStore, HashingEmbedder
from vector_memory.embedders import EmbeddingError

logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Picky(HashingEmbedder):
    """Refuses the texts with the word 'refused' (a content filter, a length limit) and answers all the others."""
    async def embed(self, texts, kind):
        if any("refused" in t for t in texts):
            raise RuntimeError("400: input refused")
        return await super().embed(texts, kind)


async def main(folder, seed):
    async with MemoryStore(os.path.join(folder, f"{seed}.db"), HashingEmbedder(64, name="old"),
                           update_distance=0, merge_distance=1e-9) as store:
        for i in range(60):
            await store.remember(f"refused word{i}")
        good = [(await store.remember(f"plain fact{i}")).memory_id for i in range(5)]
        random.seed(seed)                          # the library draws with `random`: make the run repeatable
        new = Picky(64, name="new")
        try:
            await store.reembed(new)
        except EmbeddingError:
            pass
        await new.embed(["plain fact0"], "document")    # the embedder does answer these texts
        return [(await store.get(i))["model_id"] for i in good].count(new.model_id)

folder = tempfile.mkdtemp()
try:
    moved = [asyncio.run(main(folder, seed)) for seed in range(6)]
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("expected: in each of 6 stores the 5 memories the embedder accepts are moved:", [5] * 6)
print("got:                                                                        ", moved)
sys.exit(0 if moved == [5] * 6 else 1)
