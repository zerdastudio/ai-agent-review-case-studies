"""Texts that the new embedder refuses must not stop the ones it accepts from being moved."""
import asyncio, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


class ShortOnly(HashingEmbedder):
    """A healthy model with a shorter input limit: it refuses the long texts, always answers the short ones."""
    async def embed(self, texts, kind):
        if any(len(t) > 60 for t in texts):
            raise ValueError("input too long")
        return await super().embed(texts, kind)


async def main(folder):
    store = MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(name="old"), update_distance=0.0,
                        merge_distance=0.0001)
    for i in range(100):
        await store.remember(f"long{i} " + " ".join(f"w{i}x{j}" for j in range(12)))
    short = [(await store.remember(f"short{i} fact{i}")).memory_id for i in range(5)]
    new, stuck = ShortOnly(name="new"), 0
    random.seed(1)
    try:
        await store.reembed(new)
    except EmbeddingError as e:
        print("reembed said:", str(e)[:110])
    for mid in short:
        stuck += (await store.get(mid))["model_id"] != new.model_id
    await store.close()
    print("expected: the 5 short memories, which the embedder accepts, are moved; only the 100 long ones are left")
    print(f"got: {5 - stuck} of the 5 moved, {stuck} left in the old space")
    return int(stuck > 0)

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(code)
