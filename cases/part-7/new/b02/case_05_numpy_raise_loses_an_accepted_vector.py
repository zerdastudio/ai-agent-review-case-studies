"""With numpy told to raise, a vector that the chain accepts makes `remember`, `recall` and `calibrate` fail with a
FloatingPointError: `_unit` protects its norm from `np.seterr`, and not its last line."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore
from vector_memory.calibrate import calibrate


class Small:
    """Finite numbers, one of them too small for float32: only the direction counts."""
    model_id = "small@3"

    async def embed(self, texts, kind):
        return [[1.0, 1e-42 / 3, 0.0] if "invoice" in t else [0.0, 1e-42 / 3, 1.0] for t in texts]


async def attempt(work):
    try:
        return "ok: " + str(await work)[:60]
    except Exception as e:
        return f"{type(e).__name__}: {e}"


async def go(folder, name):
    async with MemoryStore(os.path.join(folder, name), Small()) as s:
        out = {"chain": await attempt(EmbedderChain([Small()]).embed(["the invoice"])),
               "remember": await attempt(s.remember("the invoice")),
               "recall": await attempt(s.recall("the invoice")),
               "calibrate": await attempt(calibrate(Small(), paraphrases=[("invoice a", "invoice b")],
                                                    unrelated=[("invoice a", "deploy")]))}
        out["active"] = (await s.stats())["active"]
    return out

folder = tempfile.mkdtemp()
try:
    plain = asyncio.run(go(folder, "plain.db"))
    with np.errstate(all="raise"):      # what np.seterr(all="raise") does for a whole program
        strict = asyncio.run(go(folder, "strict.db"))
finally:
    shutil.rmtree(folder)
print("expected: the same answers whatever numpy is told to raise, since the chain accepts the vector")
for call in plain:
    print(f"{call:10} numpy's default: {plain[call]}")
    print(f"{'':10} all='raise':     {strict[call]}")
bad = (plain["active"] == 1 and strict["chain"].startswith("ok")
       and any(str(strict[c]).startswith("FloatingPointError") for c in ("remember", "recall", "calibrate")))
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
