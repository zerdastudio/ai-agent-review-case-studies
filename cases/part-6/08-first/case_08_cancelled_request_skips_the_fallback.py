"""An embedder whose own request task was cancelled has failed, but the chain does not ask the next one."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import EmbedderChain, MemoryStore
from vector_memory.embedders import HashingEmbedder
logging.disable(logging.CRITICAL)


class Worker(HashingEmbedder):
    """Sends its request from a task of its own, as a client that batches or shares requests does. The client then
    fails: either the request raises, or the client shuts down and cancels its own request."""
    def __init__(self, how):
        super().__init__(64, name="primary")
        self.how = how

    async def _request(self):
        if self.how == "raises":
            raise ConnectionError("connection lost")
        await asyncio.sleep(60)

    async def embed(self, texts, kind):
        request = asyncio.create_task(self._request())
        if self.how == "cancels its request":
            asyncio.get_running_loop().call_later(0.05, request.cancel)
        return await request


async def attempt(folder, how):
    chain = EmbedderChain([Worker(how), HashingEmbedder(64, name="backup")])
    async with MemoryStore(os.path.join(folder, how[:6] + ".db"), chain) as s:
        try:
            d = await s.remember("The client pays invoices within 30 days.")
            got = f"{d.op} #{d.memory_id} by {d.model_id}"
        except BaseException as e:
            got = f"raised {type(e).__name__}"
        return got, asyncio.current_task().cancelling(), (await s.stats())["active"]


async def main():
    folder = tempfile.mkdtemp()
    try:
        results = {how: await attempt(folder, how) for how in ("raises", "cancels its request")}
    finally:
        shutil.rmtree(folder)
    print("expected, both times: add #1 by backup@64, 1 memory stored (nobody cancelled the caller)")
    for how, (got, cancels, active) in results.items():
        print(f"primary {how}: {got}; cancellations asked of the caller: {cancels}; memories stored: {active}")
    if results["raises"][2] != 1:
        print("the control did not work")
        return 0
    return 1 if results["cancels its request"][2] == 0 else 0

code = asyncio.run(main())
print("exit", code)
sys.exit(code)
