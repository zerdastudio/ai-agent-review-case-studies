"""One passing failure (a 429) of the single text used as a probe must not end a reembed whose embedder answers."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Busy(HashingEmbedder):
    """Refuses three texts for good, and fails once, on its fifth call. It answers everything else."""
    calls = 0
    async def embed(self, texts, kind):
        self.calls += 1
        if any("refused" in t for t in texts):
            raise ValueError("input refused")
        if self.calls == 5:
            raise ValueError("429, try again")
        return await super().embed(texts, kind)


async def main(folder):
    store = MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(name="old"), update_distance=0.0,
                        merge_distance=0.0001)
    for t in ["first word", "refused1", "refused2", "refused3"] + [f"fine{i} fact{i}" for i in range(20)]:
        await store.remember(t)
    new = Busy(name="new")
    try:
        await store.reembed(new, batch=1)
    except EmbeddingError as e:
        print("reembed said:", str(e)[:75])
    moved = (await store.stats())["by_model"].get(new.model_id, 0)
    answers = len(await new.embed(["fine0 fact0"], "document"))
    await store.close()
    print(f"the embedder still answers: {answers == 1}; it was asked {new.calls - 1} times in the reembed")
    print("expected: 21 memories moved, only the 3 refused ones left")
    print(f"got: {moved} moved, {24 - moved} left")
    return int(moved < 21)

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(code)
