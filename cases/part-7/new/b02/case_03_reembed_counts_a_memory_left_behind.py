"""A memory moved by reembed and then merged by another store on the old embedder is left in the old space, silently."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


async def go(folder):
    path = os.path.join(folder, "m.db")

    async def merger(old, new):
        await at_merger.wait()
        return f"{old} {new}"

    at_merger = asyncio.Event()
    agent = MemoryStore(path, HashingEmbedder(name="old"), update_distance=0.01, merge_distance=0.9, merger=merger)
    merging = None

    class New(HashingEmbedder):
        calls = 0

        async def embed(self, texts, kind):
            self.calls += 1
            if self.calls == 2:            # memory 1 has been moved: the other store ends its merge now
                at_merger.set()
                await merging
            return await super().embed(texts, kind)

    async with MemoryStore(path, HashingEmbedder(name="old")) as s:
        await s.remember("client pays invoices monthly")
        await s.remember("staging database resets nightly")
        merging = asyncio.create_task(agent.remember("client pays invoices monthly by wire"))
        await asyncio.sleep(0.3)           # the other store is inside its merger
        said = None
        try:
            changed = await s.reembed(New(name="new"), batch=1)
        except EmbeddingError as e:
            changed, said = None, str(e)
        spaces = (await s.stats())["by_model"]
    await agent.close()
    print("expected: every memory under new@256, or an EmbeddingError that names the one left in the old space")
    print(f"got:      returned {changed}, error {said}, spaces {spaces}")
    return said is None and set(spaces) != {"new@256"}

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
