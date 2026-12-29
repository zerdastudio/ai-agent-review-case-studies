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


# The primary consumes the list it is given (batching with del) and then fails: the backup gets what is left.
class Consuming:
    model_id = "primary@256"

    async def embed(self, texts, kind):
        del texts[:1]                       # first batch sent
        raise ConnectionError("the second batch failed")


async def main():
    chain = EmbedderChain([Consuming(), HashingEmbedder(name="backup")])
    vectors, _ = await chain.embed(["apple", "banana"])
    async with MemoryStore(os.path.join(TMP, "m.db"), chain) as s:
        try:
            got = await s.remember("apple")
        except Exception as e:
            got = e
    return vectors, got

vectors, got = asyncio.run(main())
print("expected: 2 vectors for 2 texts, and remember() stored through the backup")
print("got     :", len(vectors), "vector(s);", repr(got))
finish(len(vectors) != 2 or isinstance(got, IndexError))
