"""numpy complex numbers pass the chain's check: float() drops the imaginary part, even one that is not finite."""
import asyncio, logging, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

VECTORS = {"The client pays within 30 days.": [complex(1, float("inf")), 1], "The office cat is called Oliver.": [complex(1, 5), 1]}


class Spectrum:
    """Answers with complex numbers (a spectrum, say), as Python's or as numpy's."""
    model_id = "primary@2"

    def __init__(self, convert):
        self.convert = convert

    async def embed(self, texts, kind):
        return [self.convert(VECTORS[t]) for t in texts]


async def go(folder):
    got = {}
    for name, convert in (("python", list), ("numpy", lambda v: np.array(v, dtype=np.complex128))):
        chain = EmbedderChain([Spectrum(convert), HashingEmbedder(64, name="backup")])
        async with MemoryStore(os.path.join(folder, name + ".db"), chain) as s:
            for text in VECTORS:
                d = await s.remember(text)
                print(f"{name} complex numbers: expected add by backup@64, got {d.op} #{d.memory_id} by {d.model_id}")
                got.setdefault(name, []).append(d.model_id)
            print(f"  memories stored: {(await s.stats())['active']} of 2 different facts")
    return int(set(got["python"]) == {"backup@64"} and "primary@2" in got["numpy"])

folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("exit", code)
sys.exit(code)
