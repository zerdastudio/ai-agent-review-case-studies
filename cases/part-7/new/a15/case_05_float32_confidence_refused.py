"""remember refuses a confidence of 0.5 when it is a numpy float32, saying it is not from 0 to 1."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    bad = False
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for i, value in enumerate((np.float64(0.5), np.float32(0.5))):
            print(f"confidence={value!r}: expected add, as 0.5 is not outside 0-1")
            try:
                print("  got", (await s.remember(f"fact{i} word{i}", confidence=value)).op)
            except ValueError as e:
                print("  got ValueError:", e)
                bad = True
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
