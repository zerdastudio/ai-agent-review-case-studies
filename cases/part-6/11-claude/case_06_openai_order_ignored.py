"""Complete order indexes that are not Python ints (1.0, "1") are ignored: every text gets the vector of another one."""
import asyncio, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as N
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore, OpenAIEmbedder
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()
TABLE = {"apple": [1.0, 0.0], "banana": [0.0, 1.0]}


class Embeddings:
    def __init__(self, kind_of_index):
        self.index = kind_of_index

    async def create(self, model, input, **extra):      # answers in reverse order, and says so in every index
        return N(data=[N(index=self.index(i), embedding=TABLE[t]) for i, t in reversed(list(enumerate(input)))])


async def main(kind_of_index):
    embedder = OpenAIEmbedder("m", client=N(embeddings=Embeddings(kind_of_index)))
    async with MemoryStore(os.path.join(TMP, kind_of_index.__name__ + ".db"), HashingEmbedder()) as s:
        await s.remember("apple")
        await s.remember("banana")
        await s.reembed(embedder)
    async with MemoryStore(os.path.join(TMP, kind_of_index.__name__ + ".db"), embedder) as s:
        return (await s.recall("apple", k=1))[0].text

try:
    got = {t.__name__: asyncio.run(main(t)) for t in (int, float, str)}
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("expected: recall('apple') finds 'apple' whatever the type of the (complete) indexes")
print("got     :", got)
bad = got["int"] == "apple" and "banana" in (got["float"], got["str"])
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
