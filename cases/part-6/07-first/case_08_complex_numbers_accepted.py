"""A vector of complex numbers is accepted as a list of numbers: half of each value is dropped, no fallback."""
import asyncio, logging, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL); warnings.simplefilter("ignore")

class Complex:                       # e.g. a model whose output went through an FFT
    model_id = "complex@2"
    async def embed(self, texts, kind):
        t = {"fact one": [1, 1j], "fact two": [1, -1j]}      # orthogonal, once the two parts are both read
        return np.array([t[x] for x in texts], dtype=np.complex64)
class Python(Complex):
    async def embed(self, texts, kind): return (await super().embed(texts, kind)).tolist()

async def main(tmp):
    backup = HashingEmbedder(64, name="backup")
    print("the same numbers as Python complex: answered by",
          (await EmbedderChain([Python(), backup]).embed(["fact one"]))[1])
    async with MemoryStore(os.path.join(tmp, "m.db"), EmbedderChain([Complex(), backup])) as m:
        a = await m.remember("fact one"); b = await m.remember("fact two")
    print("expected: the backup answers (backup@64)")
    print("got     :", a.model_id, "| 'fact two' ->", b.op, "of memory", b.memory_id, "at distance", b.distance)
    return a.model_id == Complex.model_id
tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
