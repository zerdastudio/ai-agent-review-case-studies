"""A numpy float32 confidence of 0.5 is inside 0-1, and is refused as if it were not."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    got = {}
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as store:
        for word, value in (("apple", 0.5), ("river", np.float64(0.5)), ("stone", np.float32(0.5))):
            try:
                got[type(value).__name__] = (await store.remember(word, confidence=value)).op
            except ValueError as e:
                got[type(value).__name__] = f"ValueError: {e}"
    print("expected: add for all three (0.5 is not outside 0-1)")
    for name, result in got.items():
        print(f"got {name}: {result}")
    return got["float"] == got["float64"] == "add" and got["float32"] != "add"


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
