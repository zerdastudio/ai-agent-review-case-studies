import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

from vector_memory import MemoryStore, calibrate


def line(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

TABLE = {"base": line(0.0), "dup": line(0.2), "para near": line(0.1), "para far": line(0.4), "other": line(0.8)}


class Fixed:
    model_id = "fixed@2"

    async def embed(self, texts, kind):
        return [TABLE[t] for t in texts]


async def merger(old, new):
    return "base"

UPDATE, MERGE = 0.25, 0.6
ALLOWED = {"dup": {"update"}, "para near": {"merge", "update"}, "para far": {"merge", "update"}, "other": {"add"}}


async def main(folder):
    fits = True
    for i, (text, allowed) in enumerate(ALLOWED.items()):
        async with MemoryStore(os.path.join(folder, f"{i}.db"), Fixed(), update_distance=UPDATE,
                               merge_distance=MERGE, merger=merger) as s:
            await s.remember("base")
            op = (await s.remember(text)).op
        print(f"store with {UPDATE}/{MERGE}: {text!r} -> {op}, README table wants {sorted(allowed)}")
        fits = fits and op in allowed
    pairs = dict(duplicates=[("base", "dup")], paraphrases=[("base", "para near"), ("base", "para far")],
                 unrelated=[("base", "other")])
    print("without thresholds, problems:", (await calibrate(Fixed(), **pairs)).problems)
    result = await calibrate(Fixed(), **pairs, update_distance=UPDATE, merge_distance=MERGE)
    print("expected: no problem, every pair gets the decision the table wants")
    print("got:     ", result.problems, "|", result.report().splitlines()[-1])
    return fits and bool(result.problems)

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
