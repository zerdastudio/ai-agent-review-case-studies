import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
from vector_memory import (Calibration, EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore, calibrate)
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: a fixed vector for each text."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(db):
    """calibrate approves merge_distance = the closest unrelated distance ("up to" is included). The store must then
    add that pair, not merge it. Only the other memories in the store differ between the two measures."""
    rng = np.random.default_rng(0)

    async def merger(old, new):
        return "MERGED"
    for n in range(60):
        texts = ["A", "B", "P1", "P2", "x1", "x2", "x3", "x4"]
        table = {t: rng.normal(size=64).tolist() for t in texts}
        base = np.array(table["A"])
        table["B"] = (base + 0.8 * np.array(table["B"])).tolist()        # A and B: unrelated, the closest pair
        table["P2"] = (np.array(table["P1"]) + 0.01 * np.array(table["P2"])).tolist()
        table["MERGED"] = table["A"]
        emb = Table(table)
        pairs = dict(paraphrases=[("P1", "P2")], unrelated=[("A", "B")])
        limit = (await calibrate(emb, **pairs)).distances["unrelated"][0][2]
        result = await calibrate(emb, **pairs, merge_distance=limit)
        if result.problems or not result.discriminates:
            continue
        async with MemoryStore(f"{db}{n}", emb, update_distance=0.001, merge_distance=limit, merger=merger) as s:
            for t in ("x1", "x2", "A", "x3", "x4"):
                await s.remember(t)
            before = (await s.stats())["active"]
            d = await s.remember("B")
        if before == 5 and d.op != "add":
            print(f"try {n}: calibrate measures {limit!r} for the unrelated pair and approves that merge_distance")
            print("expected: the store measures the same and adds (not closer than merge_distance)")
            print(f"got: op={d.op}, distance={d.distance!r}: two unrelated facts became {d.text!r}")
            return True
    print("no approved threshold merged its unrelated pair")
    return False


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
