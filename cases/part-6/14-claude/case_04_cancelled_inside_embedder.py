import asyncio, logging, os, shutil, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)

class Primary:                       # its shared connection task is cancelled by the client, not by our caller
    model_id = "primary@2"
    async def embed(self, texts, kind):
        connection = asyncio.create_task(asyncio.sleep(60))
        asyncio.get_running_loop().call_soon(connection.cancel)
        await connection

async def go(tmp):
    async with MemoryStore(os.path.join(tmp, "m.db"), EmbedderChain([Primary(), HashingEmbedder(64, name="backup")])) as s:
        print("expected: the primary failed, so the backup answers and the memory is added")
        try:
            d = await s.remember("deploys are frozen on Fridays")
            print("got     :", d.op, d.model_id); return False
        except asyncio.CancelledError:
            print("got     : CancelledError, though nobody cancelled the call (requests to cancel it:",
                  asyncio.current_task().cancelling(), ") | active memories:", (await s.stats())["active"])
            return asyncio.current_task().cancelling() == 0

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
