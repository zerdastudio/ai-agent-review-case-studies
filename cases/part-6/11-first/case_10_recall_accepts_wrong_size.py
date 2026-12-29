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


# A chain of the user's own that ignores `known`: remember refuses a wrong size, recall answers "nothing here".
class OwnChain(EmbedderChain):
    async def embed_from(self, texts, kind="document", known=None):
        return await super().embed_from(texts, kind)


class Model:
    model_id, size = "model@native", 4

    async def embed(self, texts, kind):
        return [[1.0] * self.size for _ in texts]


async def attempt(call):
    try:
        return await call
    except Exception as e:
        return e


async def main():
    model = Model()
    async with MemoryStore(os.path.join(TMP, "m.db"), OwnChain([model])) as s:
        await s.remember("a fact")
        model.size = 5                 # the endpoint now serves another model under the same name
        return await attempt(s.remember("another")), await attempt(s.recall("a fact"))

wrote, read = asyncio.run(main())
print("remember:", repr(wrote))
print("expected: recall refuses the vector too (EmbeddingError)")
print("got     :", repr(read))
finish(isinstance(wrote, EmbeddingError) and read == [])
