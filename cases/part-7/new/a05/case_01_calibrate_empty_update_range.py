"""calibrate: a duplicate farther than one paraphrase makes every update_distance a PROBLEM."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate

class Table:
    """A small embedder that answers from a table; with an empty table it is down."""
    def __init__(self, table, model_id):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, (1.0 - c * c) ** 0.5]

async def main(path):
    table = {"0": [1.0, 0.0], "dup": at(0.2), "near": at(0.1), "far": at(0.3), "other": at(0.8), "merged": at(0.25)}
    groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "near"), ("0", "far")], unrelated=[("0", "other")])
    e = Table(table, "t@2")
    plain = await calibrate(e, **groups)
    print("without thresholds: problems", plain.problems, "discriminates", plain.discriminates)
    async def merger(old, new):
        return "merged"
    ops = {}
    for text in ("dup", "near", "far", "other"):      # what the store really does with 0.25 / 0.5
        async with MemoryStore(f"{path}.{text}", e, update_distance=0.25, merge_distance=0.5, merger=merger) as s:
            await s.remember("0")
            ops[text] = (await s.remember(text)).op
    print("the store with update 0.25, merge 0.5:", ops)
    fits = ops == {"dup": "update", "near": "update", "far": "merge", "other": "add"}
    result = await calibrate(e, **groups, update_distance=0.25, merge_distance=0.5)
    accepted = [u / 100 for u in range(0, 80)
                if not (await calibrate(e, **groups, update_distance=u / 100)).problems]
    print("expected: no problem (duplicates update, paraphrases merge or update, unrelated add)")
    print("got:     ", result.problems)
    print("update_distance values from 0.00 to 0.79 that calibrate accepts:", accepted)
    return fits and not plain.problems and bool(result.problems) and not accepted

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
