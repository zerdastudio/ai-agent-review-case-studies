"""A memory is forgotten by a second store on the file while the merger works: the merge is written into the
forgotten memory, `remember` says "merge", and the new fact is in no active memory."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import MemoryStore


class Emb:
    model_id = "toy"
    async def embed(self, texts, kind):
        return [[1.0, 0.0] if t == "old fact" else [0.8, 0.6] for t in texts]


async def main(folder):
    path = os.path.join(folder, "m.db")
    other = MemoryStore(path, Emb())

    async def merger(old, new):
        await other.forget(1, "the user asked")
        return old + " + " + new
    s = MemoryStore(path, Emb(), update_distance=0.1, merge_distance=0.5, merger=merger)
    await s.remember("old fact")
    d = await s.remember("new fact")
    m = await s.get(d.memory_id)
    hits = await s.recall("new fact")
    await s.close()
    await other.close()
    print("remember returned:", d.op, f"#{d.memory_id}", repr(d.text))
    print("expected: the new fact is in an active memory, and recall finds it")
    print(f"got: #{d.memory_id} is {m['status']}, its text is now {m['text']!r}, recall gives {[h.text for h in hits]}")
    return m["status"] != "active" and not hits

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
