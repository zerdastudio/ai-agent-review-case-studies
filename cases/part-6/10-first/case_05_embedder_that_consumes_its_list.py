import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

class Batching(HashingEmbedder):
    """Takes its batches off the list it was given, then its provider fails."""
    async def embed(self, texts, kind):
        while texts:
            batch = [texts.pop(0) for _ in range(min(2, len(texts)))]
            raise ConnectionError(f"provider down for {len(batch)} texts")
        return []

async def go(d):
    async with MemoryStore(os.path.join(d, "m.db"),
                           EmbedderChain([Batching(name="primary"), HashingEmbedder(name="backup")])) as s:
        try:
            result = await s.remember("Deploys are frozen on Fridays")
            got = f"{result.op} under {result.model_id}"
        except Exception as e:
            result, got = e, f"{type(e).__name__}: {e}"
        return result, got, (await s.stats())["active"]

d = tempfile.mkdtemp()
try:
    result, got, active = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: the working backup answers, op=add, 1 active memory (or at worst EmbeddingError)")
print(f"got: {got}; active memories: {active}")
sys.exit(1 if isinstance(result, Exception) and not isinstance(result, EmbeddingError) else 0)
