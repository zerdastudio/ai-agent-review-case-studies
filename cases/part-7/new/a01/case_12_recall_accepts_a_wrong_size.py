"""recall does not check the query's size: with a chain of the user's own a wrong size gives [] and not an error."""
import asyncio, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, EmbeddingError, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Changing:
    model_id, size = "small@native", 3

    async def embed(self, texts, kind):
        return [[1.0] + [0.1] * (self.size - 1) for _ in texts]


class OwnChain(EmbedderChain):
    """A chain of the user's own that does not look at `known`, like the one in tests/test_cases_2.py."""
    async def embed_from(self, texts, kind="document", known=None):
        return await self.embedders[0].embed(texts, kind), self.primary, 0


async def go(path):
    e, got = Changing(), {}
    async with MemoryStore(path, OwnChain([e])) as s:
        await s.remember("a fact")
        e.size = 2                         # the endpoint now serves another model under the same name
        for name, call in (("remember", s.remember), ("recall", s.recall)):
            try:
                got[name] = await call("a fact")
            except EmbeddingError as err:
                got[name] = f"EmbeddingError: {err}"
        print("in the file:", (await s.stats())["by_model"])
    print("expected: both calls refuse a vector of 2 numbers under a stamp that has 3 here")
    for name, value in got.items():
        print(f"got:      {name} -> {value!r}")
    return got["recall"] == []


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
