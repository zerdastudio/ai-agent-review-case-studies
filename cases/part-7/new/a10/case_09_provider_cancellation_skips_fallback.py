import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Table:
    """A small embedder: a fixed vector for each text; `up = False` makes it fail."""
    def __init__(self, table, model_id):
        self.table, self.model_id, self.up = table, model_id, True

    async def embed(self, texts, kind):
        if not self.up:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def main(go):
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


async def go(path):
    """The main provider's own request is cancelled inside its client (a shared task, a pool shut down). Nobody
    cancels the call to `remember`."""
    class Primary:
        model_id = "primary@3"

        async def embed(self, texts, kind):
            request = asyncio.ensure_future(asyncio.sleep(10))
            asyncio.get_running_loop().call_soon(request.cancel)
            await request

    async with MemoryStore(path, EmbedderChain([Primary(), HashingEmbedder()])) as s:
        print("expected: the fallback answers: add, hashing-bow@256")
        try:
            d = await s.remember("a fact")
            print("got:", d.op, d.model_id)
            return False
        except asyncio.CancelledError as e:
            asked = asyncio.current_task().cancelling()
            print(f"got: {e!r}, with {asked} cancellations asked of this task; stats:", await s.stats())
            return asked == 0

main(go)
