"""calibrate rejects an update_distance that classifies every measured pair as the README table allows."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import MemoryStore, calibrate


def line(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


TABLE = {"base": [1.0, 0.0], "dup": line(0.20), "near para": line(0.10), "far para": line(0.30),
         "other": line(0.80), "merged": [1.0, 0.0]}


class Table:
    model_id = "t@2"

    async def embed(self, texts, kind):
        return [TABLE[t] for t in texts]


async def merger(old, new):
    return "merged"


async def main(folder):
    update, merge = 0.25, 0.5
    ops = {}
    for i, text in enumerate(("dup", "near para", "far para", "other")):
        async with MemoryStore(os.path.join(folder, f"{i}.db"), Table(), update_distance=update,
                               merge_distance=merge, merger=merger) as s:
            await s.remember("base")
            ops[text] = (await s.remember(text)).op
    result = await calibrate(Table(), duplicates=[("base", "dup")],
                             paraphrases=[("base", "near para"), ("base", "far para")],
                             unrelated=[("base", "other")], update_distance=update, merge_distance=merge)
    allowed = (ops["dup"] == "update" and ops["near para"] in ("update", "merge")
               and ops["far para"] in ("update", "merge") and ops["other"] == "add")
    print("store decisions with update=0.25, merge=0.5:", ops)
    print("every pair decided as the README table says it should be:", allowed)
    print("expected problems: []")
    print("got problems:     ", result.problems)
    print("got", result.report().splitlines()[-1])
    return allowed and bool(result.problems)


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
