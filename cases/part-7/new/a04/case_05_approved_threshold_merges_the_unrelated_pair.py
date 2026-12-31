import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import MemoryStore
from vector_memory.calibrate import calibrate


async def merger(old, new):
    return "MERGED " + old


async def attempt(folder, seed):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=64)
    table = {"fact a": a, "fact b": a + rng.normal(size=64), "para a": a, "para b": a + 0.05 * rng.normal(size=64)}
    for i in range(5):
        table[f"filler {i}"] = rng.normal(size=64)

    class Table:
        model_id = "table@64"

        async def embed(self, texts, kind):
            return [table.get(t, a) for t in texts]

    pairs = dict(paraphrases=[("para a", "para b")], unrelated=[("fact a", "fact b")])
    edge = (await calibrate(Table(), **pairs)).worst("unrelated", min)
    result = await calibrate(Table(), **pairs, merge_distance=edge)
    if result.problems or not result.discriminates:
        return None
    ops = []
    for fillers in (0, 5):
        async with MemoryStore(os.path.join(folder, f"{seed}_{fillers}.db"), Table(), update_distance=0.001,
                               merge_distance=edge, merger=merger) as s:
            await s.remember("fact a")
            for i in range(fillers):
                if (await s.remember(f"filler {i}")).op != "add":
                    return None
            ops.append(await s.remember("fact b"))
    alone, crowd = ops
    return edge, alone, crowd


async def go(folder):
    for seed in range(200):
        found = await attempt(folder, seed)
        if found and found[1].op == "add" and found[2].op == "merge" and found[2].neighbor_id == 1:
            edge, alone, crowd = found
            print(f"seed {seed}: calibrate approves merge_distance={edge!r}, the closest unrelated pair")
            print(f"expected: 'fact b' is added, whatever else is stored (alone: {alone.op}, {alone.distance!r})")
            print(f"got:      with 5 other memories: {crowd.op}, distance {crowd.distance!r}, text {crowd.text!r}")
            return 1
    print("no difference found")
    return 0


folder = tempfile.mkdtemp()
try:
    code = asyncio.run(go(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(code)
