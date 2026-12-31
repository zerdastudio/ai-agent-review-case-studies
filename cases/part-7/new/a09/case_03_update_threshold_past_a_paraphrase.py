import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# Every measured pair lands where the README's table wants it, and calibrate still rejects the update threshold.
def main(folder):
    vecs = {"0": [1.0, 0.0], "dup": at(0.05), "p1": at(0.1), "p2": at(0.3), "u": at(0.8)}
    e = Fixed(vecs)
    r = asyncio.run(calibrate(e, duplicates=[("0", "dup")], paraphrases=[("0", "p1"), ("0", "p2")],
                              unrelated=[("0", "u")], update_distance=0.15, merge_distance=0.5))
    async def op(t):
        async def merger(old, new):
            return "0"
        async with MemoryStore(os.path.join(folder, t + ".db"), e, update_distance=0.15, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("0")
            return (await s.remember(t)).op
    ops = {t: asyncio.run(op(t)) for t in ("dup", "p1", "p2", "u")}
    print("the real store with these thresholds decides:", ops)
    print("expected: no problem (dup: update; paraphrases: merge or update; unrelated: add)")
    print("got problems:", r.problems, "|", r.report().splitlines()[-1])
    fits = ops["dup"] == "update" and {ops["p1"], ops["p2"]} <= {"update", "merge"} and ops["u"] == "add"
    return fits and bool(r.problems)
finish(main)
