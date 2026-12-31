"""Forgetting a memory that is forgotten already adds its one text to the history again."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        d = await s.remember("client pays invoices monthly")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id)          # a retry
        texts = [(h["text"], h["reason"]) for h in await s.history(d.memory_id)]
    print("expected: one entry, the memory had one text and was forgotten once")
    print("got:     ", texts)
    return len(texts) != 1

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
