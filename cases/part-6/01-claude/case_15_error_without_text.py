"""An embedder fails with an exception whose str() fails too: the chain breaks while it writes the error down, and the
healthy fallback is never asked."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore


class ApiError(Exception):
    response = None
    def __str__(self):
        return f"status {self.response.status_code}"     # no response when the connection never opened


class Primary:
    model_id = "primary@native"
    async def embed(self, texts, kind):
        raise ApiError()


async def go(path):
    async with MemoryStore(path, EmbedderChain([Primary(), HashingEmbedder()])) as s:
        try:
            return (await s.remember("Deploys are frozen on Fridays.")).model_id
        except Exception as e:
            return e

tmp = tempfile.mkdtemp()
try:
    got = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
print(f"expected: stored by the fallback hashing-bow@256 (or EmbeddingError if all fail); got: {got!r}")
sys.exit(1 if isinstance(got, Exception) else 0)
