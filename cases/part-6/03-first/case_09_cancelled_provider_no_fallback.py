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


class Shared:
    """Its request runs in a task of its own, which the client cancels when its connection pool dies."""
    model_id = "main@2"
    async def embed(self, texts, kind):
        request = asyncio.ensure_future(asyncio.sleep(10))
        asyncio.get_running_loop().call_soon(request.cancel)
        return await request


async def go():
    chain = EmbedderChain([Shared(), Table({"fact": [1.0, 0.0]}, "backup@2")])
    async with MemoryStore(os.path.join(TMP, "m.db"), chain) as s:
        try:
            got = await s.remember("fact")
        except asyncio.CancelledError as e:
            got = e
        return got, asyncio.current_task().cancelling(), await s.stats()

got, cancelling, stats = asyncio.run(go())
print("the caller was cancelled:", bool(cancelling))
print("expected: the backup answers and the fact is stored under backup@2")
print("got:     ", repr(got), stats)
finish(isinstance(got, asyncio.CancelledError) and not cancelling)
