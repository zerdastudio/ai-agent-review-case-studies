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


# candidates=0 is below k, so it should be raised to k; it silently becomes 3k.
class Spy:
    async def rerank(self, query, documents):
        self.seen = len(documents)
        return [float(i) for i in range(len(documents))]


async def main():
    out = {}
    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder()) as s:
        for t in ("apple", "banana", "cherry", "grape", "melon", "peach", "lemon"):
            await s.remember(t)
        for c in (1, 0):
            spy = Spy()
            await s.recall("apple", k=2, reranker=spy, candidates=c)
            out[c] = spy.seen
    return out

out = asyncio.run(main())
print("k=2. expected: the reranker sees 2 documents with candidates=1 and with candidates=0")
print("got     :", out)
finish(out[1] == 2 and out[0] != 2)
