"""reembed: texts the embedder refuses stop the others, although the embedder answers those."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

class ShortTextsOnly(HashingEmbedder):
    async def embed(self, texts, kind):
        if any(len(t) > 100 for t in texts):
            raise ValueError("input too long")
        return await super().embed(texts, kind)

async def go(d):
    new = ShortTextsOnly(name="new")
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder(), update_distance=0, merge_distance=1e-9) as s:
        for i in range(150):
            await s.remember(f"long{i} " + "word " * 30)
        for i in range(2):
            await s.remember(f"short{i} fact{i}")
        await new.embed(["short0 fact0", "short1 fact1"], "document")     # the embedder does answer these two
        try:
            await s.reembed(new)
            error = None
        except EmbeddingError as e:
            error = str(e)
        return (await s.stats())["by_model"], error

random.seed(1)      # reembed draws its probes at random: a fixed draw makes the case repeatable
d = tempfile.mkdtemp()
try:
    spaces, error = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: the 150 refused stay, the 2 accepted are moved: {'hashing-bow@256': 150, 'new@256': 2}")
print("got:", spaces, "|", error)
sys.exit(1 if spaces.get("new@256", 0) < 2 else 0)
