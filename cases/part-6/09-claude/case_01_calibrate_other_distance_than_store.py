"""calibrate approves a merge_distance with which the store merges the unrelated pair it measured."""
import asyncio, logging, math, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(path):
    rng = np.random.default_rng(0)
    for trial in range(60):
        base, noise = rng.normal(size=256), rng.normal(size=256)
        table = {"fact": base.tolist(), "para": (base + 0.1 * noise).tolist(),
                 "different": (base + rng.normal(size=256)).tolist()}
        table.update({f"other {i}": rng.normal(size=256).tolist() for i in range(4)})
        pairs = dict(paraphrases=[("fact", "para")], unrelated=[("fact", "different")])
        edge = (await calibrate(Table(table), **pairs)).worst("unrelated", min)
        result = await calibrate(Table(table), **pairs, merge_distance=edge)
        approved = result.discriminates and not result.problems

        async def merger(old, new):
            return "fact"
        got = []
        for number, before in enumerate(([], [f"other {i}" for i in range(4)])):
            async with MemoryStore(f"{path}{trial}-{number}", Table(table), update_distance=0.05,
                                   merge_distance=edge, merger=merger) as s:
                for text in before + ["fact"]:
                    assert (await s.remember(text)).op == "add"
                got.append(await s.remember("different"))
        if approved and got[1].op == "merge":
            print("calibrate: unrelated pair at", repr(edge), "- merge_distance", repr(edge), "problems:", result.problems)
            print("store with only 'fact':        ", got[0].op, repr(got[0].distance))
            print("expected with 4 more memories:  add", repr(edge))
            print("got with 4 more memories:      ", got[1].op, repr(got[1].distance))
            return True
    print("expected and got: the store adds what calibrate measured as unrelated")
    return False


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
