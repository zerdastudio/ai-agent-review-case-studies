"""calibrate rejects an update_distance with which every measured pair gets an allowed decision."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(folder):
    # duplicate 0.2 (update), paraphrases 0.1 (update is allowed) and 0.3 (merge), unrelated 0.8 (add)
    e = Table({"o": at(0), "dup": at(.2), "near": at(.1), "far": at(.3), "other": at(.8)})
    groups = dict(duplicates=[("o", "dup")], paraphrases=[("o", "near"), ("o", "far")], unrelated=[("o", "other")])
    ops = {}

    async def merger(old, new):
        return "o"
    for text in ("dup", "near", "far", "other"):
        async with vm.MemoryStore(os.path.join(folder, text + ".db"), e, update_distance=.25, merge_distance=.5,
                                  merger=merger) as s:
            await s.remember("o")
            ops[text] = (await s.remember(text)).op
    print("store with update 0.25, merge 0.5:", ops)
    fits = ops == {"dup": "update", "near": "update", "far": "merge", "other": "add"}
    plain = await vm.calibrate(e, **groups)
    print("without thresholds, problems:", plain.problems)
    accepted = []
    for u in (.05, .1, .15, .2, .25, .3, .5, .7):
        r = await vm.calibrate(e, **groups, update_distance=u)
        print(f"  update_distance={u}: {r.problems}")
        accepted += [u] if not r.problems else []
    print("expected: 0.25 accepted (every pair gets the decision the README table allows)")
    print("got: accepted thresholds =", accepted)
    return fits and not plain.problems and .25 not in accepted


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
