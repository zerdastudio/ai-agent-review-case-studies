import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import HashingEmbedder, MemoryStore

TMP = tempfile.mkdtemp()


async def go():
    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder()) as s:
        d = await s.remember("alpha beta")
        await s.forget(d.memory_id, "user asked")
        mid = np.array([d.memory_id])[0]            # the same id, kept in a numpy array
        try:
            got = (await s.get(mid))["text"]
        except Exception as e:
            got = e
        return mid == d.memory_id, len(await s.history(d.memory_id)), len(await s.history(mid)), got

same, real, seen, got = asyncio.run(go())
shutil.rmtree(TMP, ignore_errors=True)
print("the two ids are equal:", bool(same))
print(f"expected: {real} history entry and get -> 'alpha beta' (or an error about the type of the id)")
print(f"got:      {seen} history entries and get -> {got!r}")
bad = same and real == 1 and seen == 0
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
