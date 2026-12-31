"""Chain [old size, new size] under one stamp, a reembed of this store almost done: 5 of 6 memories have the new
size. A new memory would have to have the new size, so a query has to look there first. It does not."""
import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
WORDS = ["zebra violin", "mountain river", "copper kettle", "orange submarine", "winter candle", "purple ladder"]


class Sized(HashingEmbedder):
    def __init__(self, dims, stop_at=None):
        super().__init__(dims)
        self.model_id, self.stop_at = "same-model", stop_at
        self.reached, self.go = asyncio.Event(), asyncio.Event()

    async def embed(self, texts, kind):
        if self.stop_at in texts:
            self.reached.set()
            await self.go.wait()
        return await super().embed(texts, kind)


async def main(folder):
    path = f"{folder}/m.db"
    async with MemoryStore(path, Sized(128)) as s:
        for w in WORDS:
            await s.remember(w)
    async with MemoryStore(path, EmbedderChain([Sized(128), Sized(256)])) as s:
        target = Sized(256, stop_at=WORDS[-1])
        moving = asyncio.create_task(s.reembed(target, batch=1))
        await target.reached.wait()
        print("sizes in the file:", (await s.stats())["by_model"])
        during = [h.text for h in await s.recall(WORDS[0], k=1)]
        moving.cancel()                    # the same file, the reembed stopped here
        await asyncio.gather(moving, return_exceptions=True)
        stopped = [h.text for h in await s.recall(WORDS[0], k=1)]
        new = await s.remember("a fresh lantern")
        size = s._conn and await s._db(lambda c: c.execute("SELECT dims FROM memories WHERE id=?", (new.memory_id,)).fetchone()[0])
    print(f"a new memory goes to size {size}; after the stop, the recall of {WORDS[0]!r} gives {stopped}")
    print(f"expected during the reembed: {[WORDS[0]]}")
    print(f"got during the reembed:      {during}")
    return during != [WORDS[0]]

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
