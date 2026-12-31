import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
import math
from vector_memory import MemoryStore
from vector_memory.calibrate import calibrate

DIST = {"d": 0.20, "p1": 0.10, "p2": 0.30, "u": 0.80}      # distance of each text from "base"


class Table:
    model_id = "table@2"

    async def embed(self, texts, kind):
        c = [1 - DIST.get(t, 0.0) for t in texts]
        return [[x, math.sqrt(1 - x * x)] for x in c]


async def merger(old, new):
    return old


async def go(folder):
    pairs = dict(duplicates=[("base", "d")], paraphrases=[("base", "p1"), ("base", "p2")], unrelated=[("base", "u")])
    print("no thresholds given, problems:", (await calibrate(Table(), **pairs)).problems)
    ops = {}
    for t in ("d", "p1", "p2", "u"):
        async with MemoryStore(os.path.join(folder, t + ".db"), Table(), update_distance=0.25, merge_distance=0.5,
                               merger=merger) as s:
            await s.remember("base")
            ops[t] = (await s.remember(t)).op
    print("the store with update 0.25, merge 0.5 decides:", ops)
    fits = ops["d"] == "update" and ops["p1"] in ("merge", "update") and ops["p2"] in ("merge", "update") \
        and ops["u"] == "add"
    print("every pair gets the decision the README table asks for:", fits)
    result = await calibrate(Table(), **pairs, update_distance=0.25, merge_distance=0.5)
    print("expected: no problems, exit code 0")
    print("got:", result.problems, "|", result.report().splitlines()[-1])
    return int(fits and bool(result.problems))


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
