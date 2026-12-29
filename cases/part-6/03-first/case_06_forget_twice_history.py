import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go():
    async with MemoryStore(os.path.join(TMP, "m.db"), Table({"fact": [1.0, 0.0]})) as s:
        await s.remember("fact")
        await s.forget(1, "user asked")
        await s.forget(1, "retry")
        return await s.history(1)

h = asyncio.run(go())
print("expected: one entry, the memory only ever had one text and changed once")
print("got:     ", [(x["text"], x["reason"]) for x in h])
finish(len(h) > 1)
