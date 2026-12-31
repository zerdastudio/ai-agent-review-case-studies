"""Forgetting a forgotten memory again writes its text into the history a second time: a text it had once is there twice."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as store:
        await store.remember("the only text")
        await store.forget(1, "user asked")
        await store.forget(1)
        got = [(h["text"], h["reason"]) for h in await store.history(1)]
        print("expected: [('the only text', 'user asked')]")
        print("got:     ", got)
        return 0 if len(got) == 1 else 1


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
