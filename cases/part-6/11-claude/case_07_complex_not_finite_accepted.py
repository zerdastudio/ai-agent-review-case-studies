"""A numpy complex value passes the check of the chain, NaN included: float() drops the imaginary part with a warning."""
import asyncio, logging, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")
TMP = tempfile.mkdtemp()


class Broken:
    model_id = "broken@2"

    async def embed(self, texts, kind):
        return [np.array([complex(1, float("nan")), complex(1, len(t))]) for t in texts]


async def main():
    async with MemoryStore(os.path.join(TMP, "m.db"), EmbedderChain([Broken(), HashingEmbedder()])) as s:
        first = await s.remember("the client pays invoices")
        return first, await s.remember("deploys are frozen on fridays"), await s.stats()

try:
    first, second, stats = asyncio.run(main())
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("finite?", np.isfinite(complex(1, float("nan"))))
print("expected: the broken embedder is refused, and both texts are added through hashing-bow@256")
print("got     :", first.op, first.model_id, "|", second.op, second.model_id, "| stats:", stats)
bad = first.model_id == "broken@2"
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
