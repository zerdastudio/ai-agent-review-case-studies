"""A numpy vector with a NaN in it (in the imaginary half of a complex number) wins the chain instead of failing."""
import asyncio, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

warnings.simplefilter("ignore")     # numpy only warns that it discards the imaginary part


class Broken:                       # e.g. an FFT-based embedder that forgot to go back to real numbers
    model_id = "broken@2"
    def __init__(self, as_list):
        self.as_list = as_list
    async def embed(self, texts, kind):
        row = np.array([complex(1, float("nan")), complex(0, 5)])
        assert not np.isfinite(row).all()
        return [row.tolist() if self.as_list else row for _ in texts]


async def go(path, as_list):
    async with MemoryStore(path, EmbedderChain([Broken(as_list), HashingEmbedder(64, name="backup")])) as s:
        return (await s.remember("The client pays invoices within 30 days.")).model_id

tmp = tempfile.mkdtemp()
try:
    got = {k: asyncio.run(go(os.path.join(tmp, k + ".db"), k == "list")) for k in ("list", "numpy")}
finally:
    shutil.rmtree(tmp)
for k, stamp in got.items():
    print(f"non-finite vector given as {k}: expected stamp backup@64, got {stamp}")
sys.exit(1 if got["numpy"] != "backup@64" else 0)
