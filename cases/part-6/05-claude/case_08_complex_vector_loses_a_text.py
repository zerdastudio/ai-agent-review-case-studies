import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
import warnings
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

warnings.simplefilter("ignore")
A, B = "invoices paid monthly", "deploys frozen friday"


class Complex:
    """Answers with complex numbers (a spectrum, say): the two texts differ in the imaginary part only."""
    model_id = "complex@2"

    def __init__(self, kind):
        self.kind = kind

    async def embed(self, texts, kind):
        return [self.kind([1 + 0j, 1 + (5j if t == A else -5j)]) for t in texts]


async def main(folder):
    ops = {}
    for name, kind in (("python", list), ("numpy", np.array)):
        chain = EmbedderChain([Complex(kind), HashingEmbedder(256, name="backup")])
        async with MemoryStore(os.path.join(folder, name + ".db"), chain) as s:
            await s.remember(A)
            d = ops[name] = await s.remember(B)
            texts = [(await s.get(i + 1))["text"] for i in range((await s.stats())["active"])]
        print(f"{name} complex numbers: {d.op} at distance {d.distance:.3f} under {d.model_id}; texts in the store: {texts}")
    print("expected both times: not a list of finite real numbers, so the backup answers and the second fact is added")
    print(f"got with numpy: {ops['numpy'].op}, and the second text is not kept anywhere" if ops["numpy"].op != "add" else "ok")
    return ops["numpy"].op != "add"

    return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
