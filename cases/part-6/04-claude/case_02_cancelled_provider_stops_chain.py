import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

# An embedder that shares one request between callers asking for the same text. When the first caller gives up, the
# shared request is cancelled, and the second caller, whom nobody cancelled, gets that CancelledError.
class Shared:
    model_id = "shared@256"
    def __init__(self):
        self.running = {}
    async def embed(self, texts, kind):
        key = (tuple(texts), kind)
        if key not in self.running:
            self.running[key] = asyncio.create_task(asyncio.sleep(60))
        await self.running[key]

async def go(tmp):
    async with MemoryStore(f"{tmp}/m.db", EmbedderChain([Shared(), HashingEmbedder()])) as s:
        first = asyncio.create_task(s.remember("the client pays in 30 days"))
        second = asyncio.create_task(s.remember("the client pays in 30 days"))
        await asyncio.sleep(0.3)
        first.cancel()
        [_, got] = await asyncio.gather(first, second, return_exceptions=True)
        active = (await s.stats())["active"]
    print("cancel requests made to the second call:", second.cancelling())
    print("expected from the second call: an add by the backup embedder, or EmbeddingError")
    print("got:", repr(got), "| memories stored:", active)
    return isinstance(got, asyncio.CancelledError) and second.cancelling() == 0 and active == 0

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
