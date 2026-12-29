"""An embedder that fails with CancelledError, though nobody cancelled the call, stops the chain: the backup is not asked."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import vector_memory as vm
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Watchdog:
    """Its client cancels its own request when the provider is too slow."""
    model_id = "main@2"

    async def embed(self, texts, kind):
        request = asyncio.ensure_future(asyncio.sleep(60))
        asyncio.get_running_loop().call_later(0.05, request.cancel)
        await request


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), EmbedderChain([Watchdog(), HashingEmbedder(64)])) as s:
        print("expected: add under hashing-bow@64, the backup")
        try:
            d = await s.remember("The client pays in 30 days")
            print("got:", d)
            bad = d.model_id != "hashing-bow@64"
        except asyncio.CancelledError as e:
            print("got:", repr(e), "| cancellations asked by the caller:", asyncio.current_task().cancelling())
            bad = True
        print("stats:", await s.stats())
    return bad


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
