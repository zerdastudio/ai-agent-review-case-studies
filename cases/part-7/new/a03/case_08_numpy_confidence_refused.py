"""A confidence of 0.5 is inside 0-1, also when it is a numpy float32 (what a model's score is)."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
import numpy as np
from vector_memory import *

async def go(path):
    bad = False
    async with MemoryStore(path, HashingEmbedder()) as s:
        for text, c in (("apple", np.float64(0.5)), ("banana", np.float32(0.5))):
            try:
                print(f"confidence={c!r}: expected add, got {(await s.remember(text, confidence=c)).op}")
            except ValueError as e:
                print(f"confidence={c!r}: expected add, got ValueError: {e}")
                bad = True
    return bad

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
