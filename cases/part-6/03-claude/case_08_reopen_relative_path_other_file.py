import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table, and fails for a text it does not know."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go():
    start = os.getcwd()
    one, two = os.path.join(TMP, "one"), os.path.join(TMP, "two")
    os.mkdir(one)
    os.mkdir(two)
    try:
        os.chdir(one)
        s = MemoryStore("memory.db", HashingEmbedder())
        d = await s.remember("red apples")
        before = await s.stats()
        await s.close()
        os.chdir(two)                       # the agent changes folder between two calls on the same store
        after = await s.stats()
        try:
            got = (await s.get(d.memory_id))["text"]
        except KeyError as e:
            got = e
        await s.close()
        return before["active"], after["active"], got, os.listdir(one), os.listdir(two)
    finally:
        os.chdir(start)

before, after, got, one, two = asyncio.run(go())
print(f"expected: a call made after close opens the same store again: {before} active memory, get(1) -> 'red apples'")
print(f"got:      {after} active memories, get(1) -> {got!r}; files: one/{one}, two/{two}")
finish(before == 1 and after == 0)
