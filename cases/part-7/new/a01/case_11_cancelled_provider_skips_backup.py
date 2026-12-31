"""An embedder whose own inner task was cancelled fails, and the backup is never asked."""
import asyncio, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class SharedRequest:
    """A primary that waits for a request running in a task of its own, which its client drops (a pool shut down)."""
    model_id = "primary@256"

    async def embed(self, texts, kind):
        request = asyncio.create_task(asyncio.sleep(10))
        asyncio.get_running_loop().call_soon(request.cancel)
        await request


async def go(path):
    backup = HashingEmbedder(name="backup")
    bad = False
    async with MemoryStore(path, EmbedderChain([SharedRequest(), backup])) as s:
        print("expected: add, stamped backup@256 (the primary failed; nobody cancelled this call)")
        try:
            d = await s.remember("Deploys are frozen on Fridays")
            print("got:     ", d.op, d.model_id)
            bad = d.model_id != backup.model_id
        except asyncio.CancelledError:
            print("got:      CancelledError out of remember; cancel requests on the calling task:",
                  asyncio.current_task().cancelling())
            bad = True
        print("memories in the file:", (await s.stats())["active"])
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
