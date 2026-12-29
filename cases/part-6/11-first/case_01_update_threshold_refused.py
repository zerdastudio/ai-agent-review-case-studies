import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# Duplicate at 0.2, paraphrases at 0.1 and 0.3, unrelated at 0.8: update 0.25 / merge 0.5 does what the README asks.
import math
from vector_memory.calibrate import calibrate


class Angles:
    model_id = "angles@2"

    async def embed(self, texts, kind):
        ds = [0.0 if t == "base" else float(t.split()[-1]) for t in texts]
        return [[1 - d, math.sqrt(1 - (1 - d) ** 2)] for d in ds]


async def merger(old, new):
    return old


async def op(text):
    path = os.path.join(TMP, text.replace(" ", "_") + ".db")
    async with MemoryStore(path, Angles(), update_distance=0.25, merge_distance=0.5, merger=merger) as s:
        await s.remember("base")
        return (await s.remember(text)).op


async def main():
    texts = ["dup 0.2", "para 0.1", "para 0.3", "unrelated 0.8"]
    ops = [await op(t) for t in texts]
    r = await calibrate(Angles(), duplicates=[("base", texts[0])], paraphrases=[("base", texts[1]), ("base", texts[2])],
                        unrelated=[("base", texts[3])], update_distance=0.25, merge_distance=0.5)
    return ops, r

ops, r = asyncio.run(main())
print("the store with update 0.25, merge 0.5 decides:", ops)
print("expected: problems == [] (duplicate updates, paraphrases update or merge, unrelated is added)")
print("got     :", r.problems)
finish(ops == ["update", "update", "merge", "add"] and bool(r.problems))
