import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm


class Worker:
    """Asks its provider in a task of its own, which its client cancels when the connection is lost."""
    model_id = "primary@2"
    async def embed(self, texts, kind):
        request = asyncio.ensure_future(asyncio.sleep(60))
        asyncio.get_running_loop().call_soon(request.cancel)
        return await request


async def go(tmp):
    chain = vm.EmbedderChain([Worker(), vm.HashingEmbedder(name="backup")])
    async with vm.MemoryStore(os.path.join(tmp, "a.db"), chain) as s:
        print("expected: add, stamped backup@256")
        bad = False
        try:
            print("got     :", await s.remember("the client pays in 30 days"))
        except asyncio.CancelledError:
            bad = asyncio.current_task().cancelling() == 0
            print("got     : CancelledError; cancellations asked of the caller's task:",
                  asyncio.current_task().cancelling())
        print("in the file:", await s.stats())
    return bad


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
