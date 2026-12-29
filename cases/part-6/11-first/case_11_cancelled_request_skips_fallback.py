"""A primary whose own request was cancelled (not the caller) takes the call down instead of leaving it to the backup."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


class Pooled:
    """Sends its request in a task of its own; its connection pool goes down and cancels the task."""
    model_id = "primary@256"

    async def embed(self, texts, kind):
        request = asyncio.create_task(asyncio.sleep(60))
        asyncio.get_running_loop().call_later(0.05, request.cancel)
        await request


async def main(folder):
    chain = EmbedderChain([Pooled(), HashingEmbedder(name="backup")])
    async with MemoryStore(os.path.join(folder, "m.db"), chain) as store:
        try:
            got = repr(await store.remember("the client pays invoices"))
            bad = False
        except asyncio.CancelledError as e:
            got, bad = repr(e), True
        print("the caller was cancelled:", bool(asyncio.current_task().cancelling()))
        print("expected: the memory is added through backup@256")
        print("got     :", got, "| active memories:", (await store.stats())["active"])
        return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
