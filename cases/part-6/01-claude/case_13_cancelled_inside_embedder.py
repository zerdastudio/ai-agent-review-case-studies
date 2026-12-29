"""The provider's own client cancels its request (a connection pool that shuts down): nobody cancelled `remember`, but
the healthy fallback is never asked and the caller gets CancelledError."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class Primary:
    model_id = "primary@native"
    async def embed(self, texts, kind):
        request = asyncio.ensure_future(asyncio.sleep(10))
        asyncio.get_running_loop().call_soon(request.cancel)   # the client drops its own request
        await request


async def go(path):
    async with MemoryStore(path, EmbedderChain([Primary(), HashingEmbedder()])) as s:
        try:
            got = (await s.remember("Deploys are frozen on Fridays.")).model_id
        except asyncio.CancelledError as e:
            got = e
        return got, asyncio.current_task().cancelling(), (await s.stats())["active"]

tmp = tempfile.mkdtemp()
try:
    got, asked, active = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print(f"cancellations asked of the caller: {asked}")
print(f"expected: stored by the fallback hashing-bow@256, 1 memory; got: {got!r}, {active} memories")
sys.exit(1 if isinstance(got, BaseException) and not asked else 0)
