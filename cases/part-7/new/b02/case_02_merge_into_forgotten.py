"""A memory forgotten in the file while the merger works: the new fact is written into the forgotten row."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


async def go(folder):
    path = os.path.join(folder, "m.db")
    other = MemoryStore(path, HashingEmbedder())

    async def merger(old, new):
        await other.forget(1, "user asked")     # another store on this file, while the LLM call runs
        return f"{old} {new}"

    async with MemoryStore(path, HashingEmbedder(), update_distance=0.01, merge_distance=0.9, merger=merger) as s:
        await s.remember("client pays invoices monthly")
        d = await s.remember("client pays invoices monthly by wire transfer")
        row, hits, stats = await s.get(d.memory_id), await s.recall("wire transfer"), await s.stats()
    await other.close()
    print("decision:", d.op, d.memory_id, repr(d.text))
    print("expected: the memory the decision names is active, and recall finds the new fact")
    print(f"got:      status {row['status']!r}, recall {[h.text for h in hits]}, stats {stats}")
    return row["status"] != "active" and not hits

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
