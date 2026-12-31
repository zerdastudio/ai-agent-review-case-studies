"""calibrate rejects thresholds that put every pair where README says it should be."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1 - c * c) ** 0.5]


async def go(path):
    table = {"0": [1.0, 0.0], "dup": at(0.2), "para near": at(0.1), "para far": at(0.4), "unrel": at(0.8)}
    dup, near, far, unrel = (("0", t) for t in ("dup", "para near", "para far", "unrel"))
    upd, mrg = 0.3, 0.6

    async def merger(old, new):
        return "0"
    ops = {}
    for i, (_, t) in enumerate((dup, near, far, unrel)):
        async with MemoryStore(f"{path}{i}", Table(table), update_distance=upd, merge_distance=mrg, merger=merger) as s:
            await s.remember("0")
            ops[t] = (await s.remember(t)).op
    right = ops == {"dup": "update", "para near": "update", "para far": "merge", "unrel": "add"}
    r = await calibrate(Table(table), duplicates=[dup], paraphrases=[near, far], unrelated=[unrel],
                        update_distance=upd, merge_distance=mrg)
    print(f"what the store does with update={upd}, merge={mrg}: {ops}")
    print(f"as README's table wants (duplicates update, paraphrases merge or update, unrelated add): {right}")
    print("expected: no problem with these thresholds")
    print(f"got:      problems {r.problems}, {r.report().splitlines()[-1]!r}")
    return right and bool(r.problems)


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
