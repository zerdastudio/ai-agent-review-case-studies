import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    bad = 0
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64)) as s:
        for i, value in enumerate((np.float64(0.5), np.float32(0.5), np.int64(1))):
            try:
                d = await s.remember(["invoices paid monthly", "deploys frozen friday", "staging reset monday"][i],
                                     confidence=value)
                print(f"confidence={value!r}: stored, {d.op}")
            except ValueError as e:
                print(f"confidence={value!r}: expected add (it is inside 0-1), got ValueError: {e}")
                bad += 1
        print("active memories: expected 3, got", (await s.stats())["active"])
    return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
