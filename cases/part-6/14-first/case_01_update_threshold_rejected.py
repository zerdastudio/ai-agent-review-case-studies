import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

class Table:
    model_id = "t@2"
    def __init__(self, t): self.t = t
    async def embed(self, texts, kind): return [self.t[x] for x in texts]

def at(d): return [1 - d, (1 - (1 - d) ** 2) ** 0.5]

async def go(tmp):
    e = Table({"0": [1.0, 0.0], "dup": at(0.20), "near": at(0.10), "far": at(0.30), "other": at(0.80), "m": at(0.05)})
    groups = dict(duplicates=[("0", "dup")], paraphrases=[("0", "near"), ("0", "far")], unrelated=[("0", "other")])
    plain = await calibrate(e, **groups)
    print("no thresholds given: discriminates", plain.discriminates, "problems", plain.problems)
    async def merge(old, new): return "m"
    ops = {}
    for t in ("dup", "near", "far", "other"):
        async with MemoryStore(os.path.join(tmp, t + ".db"), e, update_distance=0.25, merge_distance=0.55, merger=merge) as s:
            await s.remember("0")
            ops[t] = (await s.remember(t)).op
    print("what the store does with 0.25 / 0.55:", ops)
    good = ops["dup"] == "update" and ops["near"] in ("update", "merge") and ops["far"] in ("update", "merge") and ops["other"] == "add"
    given = await calibrate(e, **groups, update_distance=0.25, merge_distance=0.55)
    fits = [u / 100 for u in range(0, 55) if not (await calibrate(e, **groups, update_distance=u / 100, merge_distance=0.55)).problems]
    print("expected: no problems, every pair gets the decision the README table asks for")
    print("got     :", given.problems, "| update thresholds 0.00-0.54 that calibrate accepts:", fits)
    return good and bool(given.problems) and not plain.problems

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
