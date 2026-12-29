import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore

async def go(d):
    out = {}
    async with MemoryStore(os.path.join(d, "m.db"), HashingEmbedder()) as s:
        for i, value in enumerate((np.float64(0.5), np.float32(0.5), np.int64(1))):
            try:
                out[repr(value)] = (await s.remember(f"fact{i} number{i}", confidence=value)).op
            except ValueError as e:
                out[repr(value)] = f"ValueError: {e}"
    return out

d = tempfile.mkdtemp()
try:
    out = asyncio.run(go(d))
finally:
    shutil.rmtree(d)
print("expected: ValueError only for a confidence outside 0-1; these three are inside, so three times 'add'")
for value, got in out.items():
    print(f"got: {value} -> {got}")
sys.exit(1 if set(out.values()) != {"add"} else 0)
