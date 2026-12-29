import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


def main(tmp):
    table = {"0": at(0), "dup": at(.2), "near": at(.1), "far": at(.4), "other": at(.8)}
    groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "near"), ("0", "far")], unrelated=[("0", "other")])
    given = dict(update_distance=0.3, merge_distance=0.6)

    async def merger(old, new):
        return old

    async def op(text):
        async with vm.MemoryStore(os.path.join(tmp, text + ".db"), Table(table), merger=merger, **given) as s:
            await s.remember("0")
            return (await s.remember(text)).op
    ops = {t: asyncio.run(op(t)) for t in ("dup", "near", "far", "other")}
    print("the store with", given, "->", ops)
    fits = ops["dup"] == "update" and {ops["near"], ops["far"]} <= {"update", "merge"} and ops["other"] == "add"
    print("every pair gets what the README table asks for:", fits)
    result = asyncio.run(vm.calibrate(Table(table), **groups, **given))
    print("expected problems: []")
    print("got problems     :", result.problems)
    return fits and bool(result.problems)


finish(main)
