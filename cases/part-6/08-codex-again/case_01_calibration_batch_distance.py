"""A threshold approved at the measured boundary fails in a populated store."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class FixedEmbedder:
    model_id = "fixed@64"

    def __init__(self):
        rng = np.random.default_rng(204)
        anchor = rng.normal(size=64)
        self.vectors = {
            "anchor": anchor.tolist(),
            "paraphrase": anchor.tolist(),
            **{f"other {i}": rng.normal(size=64).tolist() for i in range(24)},
        }

    async def embed(self, texts, kind):
        return [self.vectors[text.split(" / ", 1)[0]] for text in texts]


async def merge(old, new):
    return old + " / " + new


async def run(folder):
    embedder = FixedEmbedder()
    baseline = await calibrate(
        embedder,
        paraphrases=[("anchor", "paraphrase")],
        unrelated=[("anchor", f"other {i}") for i in range(24)],
    )
    async with MemoryStore(folder / "probe.db", embedder, update_distance=0,
                           merge_distance=1e-6) as probe:
        await probe.remember("anchor")
        for i in range(24):
            await probe.remember(f"other {i}")

        # Rank with all rows present. Use the same operand order as remember.
        counterexample = None
        for anchor, incoming, measured in baseline.distances["unrelated"]:
            hits = await probe.recall(incoming, k=25)
            in_store = next(hit.distance for hit in hits if hit.text == anchor)
            if in_store < measured:
                counterexample = (anchor, incoming, measured)
                break
    if counterexample is None:
        print("Expected and got: no tested store distance fell below calibration.")
        return 0
    anchor, incoming, threshold = counterexample
    groups = dict(paraphrases=[(anchor, "paraphrase")], unrelated=[(anchor, incoming)])
    verdict = await calibrate(embedder, **groups, merge_distance=threshold)
    async with MemoryStore(folder / "one_row.db", embedder, update_distance=0,
                           merge_distance=threshold, merger=merge) as single:
        await single.remember(anchor)
        control = await single.remember(incoming)
    async with MemoryStore(folder / "case.db", embedder, update_distance=0,
                           merge_distance=threshold, merger=merge) as store:
        # Keep one ordinary memory under the same stamp. Search must use a matrix
        # with two rows, and either neighbour must produce an add for this fact.
        await store.remember(anchor)
        filler = next(name for name in embedder.vectors if name.startswith("other ") and name != incoming)
        await store.remember(filler)
        if (await store.stats())["active"] != 2:
            print("Expected: two setup memories; got a different store size, so the case could not reproduce")
            return 0
        decision = await store.remember(incoming)
        print(f"Expected: approved threshold {threshold:.10f} gives add for unrelated pair")
        print(f"Got: {verdict.report().splitlines()[-1]}; one row: {control.op}; "
              f"two rows: {decision.op} at {decision.distance:.10f}")
        return int(not verdict.problems and control.op == "add" and decision.op == "merge"
                   and decision.neighbor_id == 1 and decision.distance < threshold)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
