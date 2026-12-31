import asyncio, logging, os, random, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import *


async def main(path):
    """While the merger works, another store on the file forgets the old memory: the new fact must not vanish."""
    other = MemoryStore(path, HashingEmbedder())

    async def merger(old, new):
        await other.forget(1, "wrong")
        return old + "; also " + new

    async with other, MemoryStore(path, HashingEmbedder(), update_distance=0.01, merge_distance=0.9,
                                  merger=merger) as s:
        await s.remember("alpha beta gamma")
        d = await s.remember("alpha beta delta")
        row = await s.get(d.memory_id)
        found = [h.text for h in await s.recall("alpha beta delta")]
    print("expected: the memory that the decision names is active, and recall finds the new fact")
    print("got:      decision", d.op, "in", d.memory_id, "| status of that memory:", row["status"], "| recall:", found)
    return row["status"] != "active" and not any("delta" in t for t in found)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(asyncio.wait_for(main(os.path.join(folder, "m.db")), 20))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
