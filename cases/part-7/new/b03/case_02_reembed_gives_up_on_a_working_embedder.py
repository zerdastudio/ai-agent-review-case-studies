"""An embedder that works but refuses many of the texts: reembed leaves behind memories it would have accepted."""
import asyncio, logging, random, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
random.seed(1)


class ShortOnly(HashingEmbedder):
    """A model with a smaller input limit: it refuses a call with a text of more than 40 characters."""
    async def embed(self, texts, kind):
        if any(len(t) > 40 for t in texts):
            raise ValueError("input too long")
        return await super().embed(texts, kind)


async def main(folder):
    async with MemoryStore(f"{folder}/m.db", HashingEmbedder(256, name="old"), update_distance=0,
                           merge_distance=1e-9) as s:
        for i in range(300):
            await s.remember(f"long{i} " + "considerable explanation follows here " * 2)
        for i in range(3):
            await s.remember(f"short{i} lantern")
        new, error = ShortOnly(256, name="new"), None
        try:
            await s.reembed(new)
        except EmbeddingError as e:
            error = str(e)
        by_model = (await s.stats())["by_model"]
        alone = [len(await new.embed([f"short{i} lantern"], "document")) for i in range(3)]
    print("the embedder accepts each short text:", alone == [1, 1, 1])
    print("expected: the 3 accepted memories are moved -> {'new@256': 3, 'old@256': 300}")
    print("got:     ", by_model, "|", (error or "")[:90])
    return by_model.get("new@256", 0) != 3

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
