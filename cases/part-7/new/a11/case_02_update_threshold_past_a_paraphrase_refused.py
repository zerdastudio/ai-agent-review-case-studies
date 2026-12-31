"""calibrate refuses an update threshold that classifies every pair as README asks."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import calibrate as _calibrate_fn


class Table:
    """A small embedder: text -> vector, from a table."""
    def __init__(self, table, model_id):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def case(folder):
    def at(d):
        c = 1.0 - d
        return [c, (1.0 - c * c) ** 0.5]
    dist = {"dup": 0.2, "para near": 0.1, "para far": 0.3, "other": 0.8}
    emb = Table({"base": [1.0, 0.0], **{t: at(d) for t, d in dist.items()}}, "t@2")
    pairs = dict(duplicates=[("base", "dup")], paraphrases=[("base", "para near"), ("base", "para far")],
                 unrelated=[("base", "other")])
    UPD, MRG = 0.25, 0.5

    async def merger(old, new):
        return old
    wanted = {"dup": {UPDATE}, "para near": {UPDATE, MERGE}, "para far": {UPDATE, MERGE}, "other": {ADD}}
    right = True
    for i, (text, ops) in enumerate(wanted.items()):
        async with MemoryStore(os.path.join(folder, f"{i}.db"), emb, update_distance=UPD, merge_distance=MRG,
                               merger=merger) as s:
            await s.remember("base")
            op = (await s.remember(text)).op
        print(f"the store, with update {UPD} and merge {MRG}: {text!r} -> {op} (README wants {'/'.join(sorted(ops))})")
        right = right and op in ops
    plain = await _calibrate_fn(emb, **pairs)
    result = await _calibrate_fn(emb, **pairs, update_distance=UPD, merge_distance=MRG)
    print("without thresholds, problems:", plain.problems)
    print("expected with these thresholds: no problem; got:", result.problems)
    return right and not plain.problems and bool(result.problems)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
