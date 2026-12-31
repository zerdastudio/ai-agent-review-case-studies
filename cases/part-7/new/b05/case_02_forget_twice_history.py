"""forget on a forgotten memory writes its one text into the history again."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore

async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        d = await s.remember("the client pays in 30 days")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id)
        return await s.history(d.memory_id)

folder = tempfile.mkdtemp()
try:
    h = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("expected: 1 entry, the only text the memory ever had, forgotten once ('user asked')")
print(f"got: {len(h)} entries:", [(x["text"], x["reason"]) for x in h])
sys.exit(len(h) != 1)
