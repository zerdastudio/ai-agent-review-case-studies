"""forget on a memory already forgotten writes its text in the history a second time."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        d = await s.remember("Deploys are frozen on Fridays.")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id, "retry")
        return [(h["text"], h["reason"]) for h in await s.history(d.memory_id)]

folder = tempfile.mkdtemp()
try:
    got = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder)
print("expected: the one text this memory had, once: [('Deploys are frozen on Fridays.', 'user asked')]")
print("got:     ", got)
sys.exit(len(got) != 1)
