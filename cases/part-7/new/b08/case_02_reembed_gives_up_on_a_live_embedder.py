"""An embedder that answers some memories and refuses others: reembed stops before it asks for the ones it answers."""
import asyncio, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import logging
import random
logging.disable(logging.CRITICAL)
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore

N = 200


class Picky(HashingEmbedder):
    """Always up: it refuses the long texts (over its limit), and answers the others."""
    asked = ()

    async def embed(self, texts, kind):
        self.asked = (*self.asked, *texts)
        if any(len(t) > 100 for t in texts):
            raise RuntimeError("text too long")
        return await super().embed(texts, kind)


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(name="old"), update_distance=0) as store:
        for i in range(N):
            await store.remember(f"w{i}a w{i}b w{i}c" + " long" * (0 if i >= N - 5 else 30 + i))
        ids = [i for i in range(1, N + 1) if len((await store.get(i))["text"]) < 100]            
        assert len(ids) == 5, "the store did not keep the texts apart"
        new = Picky(name="new")
        try:
            await store.reembed(new)
        except EmbeddingError as e:
            print("EmbeddingError:", str(e)[:110])
        moved = [i for i in ids if (await store.get(i))["model_id"] == new.model_id]
        never = [i for i in ids if (await store.get(i))["text"] not in new.asked[N:]]
        print(f"expected: the 5 memories that the embedder answers are moved: {ids}")
        print(f"got:      moved {moved}; never asked again after the first batches failed: {never}")
        return 0 if moved == ids else 1


random.seed(3)   # the library draws its samples at random: the same ones every time
folder = tempfile.mkdtemp()
try:
    code = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
