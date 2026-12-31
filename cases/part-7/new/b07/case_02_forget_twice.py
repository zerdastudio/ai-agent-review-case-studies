"""forget on a memory already forgotten writes its text in the history a second time."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        d = await s.remember("The client pays within 30 days.")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id, "cleanup job")
        got = [(h["text"], h["reason"]) for h in await s.history(d.memory_id)]
    print("the memory had one text and was active until one forget")
    print("expected history: 1 entry, reason 'user asked'")
    print(f"got: {len(got)} entries: {got}")
    return len(got) != 1

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
