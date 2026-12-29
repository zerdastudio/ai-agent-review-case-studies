import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import math
def at(d):
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]

T = {"0": [1.0, 0.0], "dup": at(0.2), "para near": at(0.1), "para far": at(0.3), "other": at(0.8)}
P = dict(duplicates=[("0", "dup")], paraphrases=[("0", "para near"), ("0", "para far")], unrelated=[("0", "other")])


async def go():
    plain = await vm.calibrate(Table(T), **P)
    given = await vm.calibrate(Table(T), **P, update_distance=0.25, merge_distance=0.5)
    async def merger(a, b): return "0"
    ops = {}
    for i, t in enumerate(("dup", "para near", "para far", "other")):
        async with MemoryStore(os.path.join(TMP, f"{i}.db"), Table(T), update_distance=0.25, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("0")
            ops[t] = (await s.remember(t)).op
    return plain, given, ops

plain, given, ops = asyncio.run(go())
print("without thresholds, problems:", plain.problems)
print("what the store does with update 0.25, merge 0.5:", ops)
right = (ops["dup"] == "update" and ops["other"] == "add"
         and {ops["para near"], ops["para far"]} <= {"update", "merge"})
print("expected: every pair is treated as the README table says, so no problem is reported")
print("got:     ", given.problems, "|", given.report().splitlines()[-1])
finish(right and not plain.problems and bool(given.problems))
