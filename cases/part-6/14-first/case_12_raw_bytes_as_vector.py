import asyncio, logging, os, shutil, sys, tempfile, warnings
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL); warnings.simplefilter("ignore")

class Primary:            # a provider client that hands over the raw float32 buffer, not decoded
    model_id = "primary@4"
    def __init__(self, wrap): self.wrap = wrap
    async def embed(self, texts, kind):
        v = {"cats": [1, 0, 0, 0], "tax": [-1, 0, 0, 0]}
        return [self.wrap(np.array(v[t], dtype=np.float32).tobytes()) for t in texts]

async def go(tmp, wrap):
    chain = EmbedderChain([Primary(wrap), HashingEmbedder(64, name="backup")])
    async with MemoryStore(os.path.join(tmp, wrap.__name__), chain, update_distance=0.15, merge_distance=0.3) as s:
        await s.remember("cats")
        d = await s.remember("tax")     # the real vectors are opposite: distance 2
        return d.model_id, d.op, d.distance, (await s.stats())["active"]

tmp = tempfile.mkdtemp()
try: got = {w.__name__: asyncio.run(go(tmp, w)) for w in (bytes, bytearray, memoryview)}
finally: shutil.rmtree(tmp)
print("expected: raw bytes are not a list of numbers, so the backup answers and both facts are added")
for k, v in got.items(): print(f"got     : {k:10} stamp, op, distance, active = {v}")
sys.exit(1 if got["memoryview"][0] == "primary@4" else 0)
