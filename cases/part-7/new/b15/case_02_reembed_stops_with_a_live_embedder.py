"""Many texts refused by a working embedder: reembed must still move the ones it accepts."""
import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

class Picky(HashingEmbedder):
    """Up all the time; refuses (as a provider with a content or length limit) the texts with 'long'."""
    async def embed(self, texts, kind):
        if any("long" in t for t in texts):
            raise ValueError("400: input refused")
        return await super().embed(texts, kind)

BAD, GOOD, RUNS = 400, 2, 3
random.seed(1)          # reembed draws its samples with `random`: the same draw at every run of this case
async def main(folder):
    new = Picky(name="new")
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(name="old"), update_distance=0,
                           merge_distance=1e-9) as s:
        for i in range(BAD):
            await s.remember(f"long text number{i}")
        for i in range(GOOD):
            await s.remember(f"short fact{i}")
        said = []
        for _ in range(RUNS):          # "Run it again"
            try:
                await s.reembed(new)
            except EmbeddingError as e:
                said.append(str(e)[:90])
        return (await s.stats())["by_model"], said, len((await new.embed(["short fact0"], "document"))[0])

folder = tempfile.mkdtemp()
try:
    spaces, said, alive = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
moved = spaces.get("new@256", 0)
print(f"expected: the {GOOD} texts the embedder accepts are moved, the {BAD} refused ones are left")
print(f"got:      {moved} moved after {RUNS} runs; spaces {spaces}; the embedder answers ({alive} numbers)")
print("said:    ", said[-1])
sys.exit(1 if moved < GOOD else 0)
