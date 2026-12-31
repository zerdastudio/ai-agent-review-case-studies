"""The calls of README's API table, written with the arguments in the order the table gives."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *

async def go(path):
    bad = False
    async with MemoryStore(path, HashingEmbedder()) as s:
        for shown, call in (("remember(text, confidence=0.5)", lambda: s.remember("apple", 0.9)),
                            ("recall(query, k=5, min_confidence=0.0, ...)", lambda: s.recall("apple", 5, 0.0))):
            try:
                print(f"README: {shown}: positional call works: {await call()}")
            except TypeError as e:
                print(f"README: {shown}: expected the positional call to work, got TypeError: {e}")
                bad = True
    return bad

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
