"""history() "returns every text a memory had": a memory with one text, forgotten twice, shows two."""
import asyncio, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    async with MemoryStore(f"{folder}/m.db", HashingEmbedder()) as s:
        m = (await s.remember("zebra violin")).memory_id
        await s.forget(m, "user asked")
        await s.forget(m, "retry")          # nothing changes: it is forgotten already
        got = [(h["text"], h["reason"]) for h in await s.history(m)]
    print("expected: one entry, the memory had one text and changed once")
    print("got:     ", got)
    return len(got) != 1

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if bad else 0)
