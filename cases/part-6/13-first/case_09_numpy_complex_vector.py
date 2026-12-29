"""A vector of numpy complex numbers is accepted without its imaginary part, instead of falling back: two facts look the same and one is dropped."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import warnings
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

warnings.simplefilter("ignore")
TABLE = {"client pays monthly": [1 + 0j, 0 + 0j], "server runs linux": [1 + 0j, 0 + 9j]}


class Complex:
    model_id = "complex@2"

    def __init__(self, as_numpy):
        self.as_numpy = as_numpy

    async def embed(self, texts, kind):
        return [np.array(TABLE[t]) if self.as_numpy else TABLE[t] for t in texts]


def main(folder):
    async def go(as_numpy):
        chain = EmbedderChain([Complex(as_numpy), HashingEmbedder(64)])
        async with MemoryStore(os.path.join(folder, f"{as_numpy}.db"), chain) as s:
            ds = [await s.remember(t) for t in TABLE]
            return [(d.op, d.model_id) for d in ds], (await s.stats())["active"]
    control, got = asyncio.run(go(False)), asyncio.run(go(True))
    print("expected (what Python's own complex numbers give: refused, the fallback answers):", control)
    print("got with numpy's complex numbers:", got)
    return control[1] == 2 and got[1] == 1 and got[0][1][0] == "update"


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
