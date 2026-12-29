import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Shares:
    """An embedder that shares one request between callers. The provider's client cancels that request (not the
    caller's task), as a connection pool that shuts down does."""
    model_id = "primary@64"

    async def embed(self, texts, kind):
        request = asyncio.ensure_future(asyncio.sleep(10))
        asyncio.get_running_loop().call_soon(request.cancel)
        return await request


async def main(folder):
    backup = HashingEmbedder(64, name="backup")
    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([Shares(), backup])) as s:
        print("the primary's own request is cancelled; nobody cancelled remember()")
        print("expected: the backup answers, op add under backup@64")
        try:
            d = await s.remember("invoices paid monthly")
            print("got:", d.op, d.model_id)
            return False
        except asyncio.CancelledError as e:
            print(f"got: {e!r}; cancel requests on the caller's task: {asyncio.current_task().cancelling()}; "
                  f"active memories: {(await s.stats())['active']}")
            return asyncio.current_task().cancelling() == 0

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
