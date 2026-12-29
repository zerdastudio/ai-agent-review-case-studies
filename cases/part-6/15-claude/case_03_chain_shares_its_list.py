import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm


class Batching:
    """Takes the texts off the list as it sends them, and its provider is down."""
    model_id = "primary@2"
    async def embed(self, texts, kind):
        while texts:
            batch = [texts.pop(0)]
            raise ConnectionError("provider down")


async def go(tmp):
    chain = vm.EmbedderChain([Batching(), vm.HashingEmbedder(name="backup")])
    vectors, stamp = await chain.embed(["the client pays in 30 days"])
    print(f"chain.embed of 1 text: expected 1 vector from backup@256; got {len(vectors)} from {stamp}")
    print("remember: expected the backup to store it (documented errors: ValueError, EmbeddingError)")
    async with vm.MemoryStore(os.path.join(tmp, "a.db"), chain) as s:
        try:
            print("got     :", await s.remember("the client pays in 30 days"))
        except Exception as e:
            print(f"got     : {type(e).__name__}: {e}")
        print("in the file:", await s.stats())
    return len(vectors) != 1


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
