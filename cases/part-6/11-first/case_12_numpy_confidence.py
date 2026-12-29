"""A confidence of 0.5 that is a numpy float32 is refused as if it were outside 0-1."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


async def main(folder):
    bad = False
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as store:
        for text, value in (("apple pie", np.float64(0.5)), ("river boat", np.float32(0.5)), ("moon rock", np.int64(1))):
            try:
                got = (await store.remember(text, confidence=value)).op
            except ValueError as e:
                got, bad = f"ValueError: {e}", True
            print(f"{value!r}: expected add, got {got}")
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
