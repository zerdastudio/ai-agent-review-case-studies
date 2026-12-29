"""A confidence inside 0-1 that comes from numpy (float32, int64) is refused as if it were outside."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def go(path):
    bad = 0
    async with MemoryStore(path, HashingEmbedder()) as s:
        for i, c in enumerate((0.5, np.float64(0.5), np.float32(0.5), np.int64(1))):
            try:
                got = (await s.remember(f"word{i}", confidence=c)).op
            except ValueError as e:
                got, bad = f"ValueError: {e}", 1
            print(f"{type(c).__name__} {c}: expected add, got {got}")
    return bad

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp)
sys.exit(bad)
