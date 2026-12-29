import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# Forgetting a memory twice: it had one text, history gives two.
async def main():
    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder()) as s:
        await s.remember("apple")
        await s.forget(1, "user asked")
        await s.forget(1)
        return await s.history(1)

h = asyncio.run(main())
print("expected: 1 entry, the only text the memory had, forgotten once")
print("got     :", [(x["text"], x["reason"]) for x in h])
finish(len(h) != 1)
