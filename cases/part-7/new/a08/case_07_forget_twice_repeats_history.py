import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        d = await s.remember("The office is in Rome.")
        await s.forget(d.memory_id, "user asked")
        await s.forget(d.memory_id)               # already forgotten: nothing changes
        got = [(h["text"], h["reason"]) for h in await s.history(d.memory_id)]
    print("expected: one entry, the memory had one text and was forgotten once")
    print(f"got:      {got}")
    return len(got) != 1

if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
