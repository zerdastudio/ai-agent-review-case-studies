"""remember refuses a confidence between 0 and 1 when it is a numpy float32 (what most models return)."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import *


async def go(d):
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder()) as s:
        x = await s.remember("alpha", confidence=np.float64(.5))
        print("np.float64(0.5):", x.op)
        print("expected: np.float32(0.5) is stored too (ValueError is for a confidence outside 0-1)")
        try:
            print("got:     ", (await s.remember("bravo", confidence=np.float32(.5))).op)
            return 0
        except ValueError as e:
            print("got:      ValueError:", e)
            return 1
d = tempfile.mkdtemp()
try:
    code = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
