import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore


async def go(folder):
    got = {}
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for i, value in enumerate((0.5, np.float64(0.5), np.float32(0.5), np.int64(1))):
            try:
                d = await s.remember(f"subject{i} number{i}", confidence=value)
                got[repr(value)] = f"stored with {(await s.get(d.memory_id))['confidence']}"
            except ValueError as e:
                got[repr(value)] = f"ValueError: {e}"
    print("expected: the four values are numbers from 0 to 1: all stored")
    for value, result in got.items():
        print(f"got:      {value}: {result}")
    return any(r.startswith("ValueError") for r in got.values())

if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
