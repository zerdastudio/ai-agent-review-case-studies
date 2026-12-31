"""reembed stops early, and leaves good memories behind, though the embedder still answers them."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


class ShortTextsOnly(HashingEmbedder):
    """Like a provider with an input limit: it refuses a long text, and always answers a short one."""
    asked = ()

    async def embed(self, texts, kind):
        self.asked = [*self.asked, *texts]
        if any(len(t) > 40 for t in texts):
            raise RuntimeError("input too long")
        return await super().embed(texts, kind)


async def main(folder):
    random.seed(1)   # the library draws its samples with `random`: this makes the run repeatable
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64, name="old"),
                           update_distance=0, merge_distance=1e-9) as s:
        for i in range(150):
            await s.remember(f"long{i} " + "wordy " * 10)
        good = [(await s.remember(f"short{i}")).memory_id for i in range(3)]
        new = ShortTextsOnly(64, name="new")
        try:
            await s.reembed(new)
            error = None
        except EmbeddingError as e:
            error = str(e)[:90]
        moved = [i for i in good if (await s.get(i))["model_id"] == new.model_id]
        alone = await new.embed(["short0"], "document")
        print("expected: the 3 short memories, which the embedder accepts, are moved:", good)
        print("got:      moved", moved, "| EmbeddingError:", error)
        print("the embedder still answers a short text:", len(alone) == 1)
        return moved != good

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
