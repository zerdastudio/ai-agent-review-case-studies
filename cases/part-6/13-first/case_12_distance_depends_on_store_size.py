"""calibrate approves a merge_distance equal to the closest unrelated pair; the store, with a few more memories in it,
measures the same pair a little closer (the matrix product rounds otherwise) and merges the two facts."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import numpy as np
from vector_memory import MemoryStore, calibrate


class Emb:
    model_id = "random@256"

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        base, noise = rng.normal(size=256), lambda: rng.normal(size=256)
        self.t = {"fact a": base, "fact b": base + noise(), "same a": base, "same b": base + 0.1 * noise(),
                  "merged": base, **{f"other {i}": noise() for i in range(6)}}

    async def embed(self, texts, kind):
        return [self.t[x].tolist() for x in texts]


async def merger(old, new):
    return "merged"


def main(folder):
    async def go():
        for seed in range(60):
            e = Emb(seed)
            groups = dict(paraphrases=[("same a", "same b")], unrelated=[("fact a", "fact b")])
            edge = (await calibrate(e, **groups)).worst("unrelated", min)
            result = await calibrate(e, **groups, merge_distance=edge)
            ops = []
            for others in (0, 6):
                async with MemoryStore(os.path.join(folder, f"{seed}_{others}.db"), e, update_distance=0.05,
                                       merge_distance=edge, merger=merger) as s:
                    await s.remember("fact a")
                    for i in range(others):
                        await s.remember(f"other {i}")
                    ops.append(await s.remember("fact b"))
            if result.discriminates and not result.problems and [d.op for d in ops] == ["add", "merge"]:
                print(f"seed {seed}: merge_distance {edge!r}, calibrate's problems: {result.problems}")
                print("expected: add, however many memories there are")
                for n, d in zip((1, 7), ops):
                    print(f"got with {n} in the store: {d.op}, nearest #{d.neighbor_id} at {d.distance!r}")
                return True
        return False
    return asyncio.run(go())


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
