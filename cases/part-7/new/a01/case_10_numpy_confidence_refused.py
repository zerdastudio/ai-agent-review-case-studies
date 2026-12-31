"""A confidence inside 0-1 is refused as 'not a number from 0 to 1' when it is a numpy float32."""
import asyncio, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


async def go(path):
    got = {}
    async with MemoryStore(path, HashingEmbedder()) as s:
        for i, value in enumerate((np.float64(0.5), np.float32(0.5))):
            try:
                d = await s.remember(f"fact{i} word{i} other{i}", confidence=value)
                got[type(value).__name__] = (await s.get(d.memory_id))["confidence"]
            except ValueError as e:
                got[type(value).__name__] = f"ValueError: {e}"
    print("expected: both 0.5 stored: {'float64': 0.5, 'float32': 0.5} (ValueError is for a confidence outside 0-1)")
    print("got:     ", got)
    return got != {"float64": 0.5, "float32": 0.5}


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
