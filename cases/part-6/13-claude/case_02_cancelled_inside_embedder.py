"""An embedder whose own inner task was cancelled has failed: the chain should try the next one."""
import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


class Watchdog:
    """A primary that cancels its own request when it takes too long. Nobody cancels the caller."""
    model_id = "primary@64"

    async def embed(self, texts, kind):
        request = asyncio.ensure_future(asyncio.sleep(60))
        asyncio.get_running_loop().call_later(0.05, request.cancel)
        await request


async def main(folder):
    async with MemoryStore(str(folder / "m.db"), EmbedderChain([Watchdog(), HashingEmbedder(64)])) as store:
        try:
            got = (await store.remember("the client pays monthly")).op
        except BaseException as e:
            got = repr(e)
        print("cancellations asked of the caller:", asyncio.current_task().cancelling())
        print("expected: add, made by the fallback hashing-bow@64")
        print("got:", got, "| stored:", (await store.stats())["active"])
    return got != "add"

folder = Path(tempfile.mkdtemp())
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(bad)
