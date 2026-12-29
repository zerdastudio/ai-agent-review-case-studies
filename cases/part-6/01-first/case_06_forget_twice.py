"""forget on a memory already forgotten writes its text to the history again: a change that never happened."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(path):
    async with MemoryStore(path, HashingEmbedder()) as s:
        d = await s.remember("Deploys are frozen on Fridays.")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id)        # e.g. a retry by the agent
        return await s.history(d.memory_id)

tmp = tempfile.mkdtemp()
try:
    h = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print("the memory had one text and was forgotten once; expected history: 1 entry")
print(f"got {len(h)}:", [(x["text"], x["reason"]) for x in h])
sys.exit(1 if len(h) != 1 else 0)
