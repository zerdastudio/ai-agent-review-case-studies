"""calibrate rejects an update_distance that sorts every pair as the README's table says."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


async def main(folder):
    table = {"0": at(0), "dup": at(0.2), "near": at(0.1), "far": at(0.3), "other": at(0.8), "merged": at(0)}
    groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "near"), ("0", "far")], unrelated=[("0", "other")])
    ops = {}

    async def merger(old, new):
        return "merged"
    for name in ("dup", "near", "far", "other"):
        async with MemoryStore(os.path.join(folder, name), Table(table), update_distance=0.25, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("0")
            ops[name] = (await s.remember(name)).op
    print("the store with update 0.25, merge 0.5 does:", ops)
    right = ops == {"dup": "update", "near": "update", "far": "merge", "other": "add"}
    print("every pair does what the README's table asks:", right)
    result = await vm.calibrate(Table(table), **groups, update_distance=0.25, merge_distance=0.5)
    print("expected: no problems\ngot:", result.problems)
    print(result.report().splitlines()[-1])
    return right and bool(result.problems)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
