import asyncio, logging, shutil, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore

# The id of a stored memory, held as a numpy integer (as it comes out of an array or a table of ids).
async def go(tmp):
    async with MemoryStore(f"{tmp}/m.db", HashingEmbedder()) as s:
        d = await s.remember("the client pays in 30 days")
        await s.forget(d.memory_id)
        mid = np.array([d.memory_id])[0]
        real, got = await s.history(d.memory_id), await s.history(mid)
        try:
            known = (await s.get(mid))["text"]
        except KeyError as e:
            known = repr(e)
    print(f"id {mid!r}, equal to the stored id: {bool(mid == d.memory_id)}")
    print("expected history: 1 entry, as in the file (or an error on the type); got:", got)
    print("expected get: the memory; got:", known)
    return len(real) == 1 and got == []

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
