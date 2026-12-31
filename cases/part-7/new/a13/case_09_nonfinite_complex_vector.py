import asyncio, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
import vector_memory as vm


import logging, warnings
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")


class Broken:
    """A primary whose reply is a numpy array with values that are not finite."""
    model_id = "broken@2"

    def __init__(self, values):
        self.values = values

    async def embed(self, texts, kind):
        return np.array([self.values for _ in texts])


async def main(folder):
    got = {}
    for name, values in (("real", [1.0, float("nan")]), ("complex", [complex(1, float("nan")), complex(2, float("inf"))])):
        chain = vm.EmbedderChain([Broken(values), vm.HashingEmbedder(8)])
        async with vm.MemoryStore(os.path.join(folder, name + ".db"), chain) as s:
            got[name] = (await s.remember("apple")).model_id
        print(name, "finite:", bool(np.isfinite(np.array(values)).all()), "-> stored under", got[name])
    print("expected: both replies refused, the fallback hashing-bow@8 answers")
    print("got:     ", got)
    return got["complex"] != "hashing-bow@8"


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
