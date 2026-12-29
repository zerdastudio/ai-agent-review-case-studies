"""An approved threshold changes behavior when unrelated rows are present."""

import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate

logging.disable(logging.CRITICAL)


class Provider:
    model_id = "fixed@64"

    def __init__(self):
        raw = np.random.default_rng(12).normal(size=(8, 64))
        raw[7] = raw[0] + 0.6 * raw[7]
        self.vectors = {str(i): row.tolist() for i, row in enumerate(raw)}
        self.vectors["merged"] = self.vectors["0"]

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def merge(old, new):
    return "merged"


async def check(folder):
    embedder = Provider()
    pairs = dict(paraphrases=[("0", "7")], unrelated=[("1", "7")])
    measured = await calibrate(embedder, **pairs)
    edge = measured.distances["paraphrases"][0][2]
    threshold = edge + 1e-8
    approved = await calibrate(embedder, **pairs, merge_distance=threshold)
    print(f"Measured paraphrase distance: {edge:.12f}")
    print(f"Merge threshold: {threshold:.12f}")
    print(approved.report().splitlines()[-1])
    decisions = []
    for count in (1, 7):
        path = str(folder / f"rows-{count}.db")
        async with MemoryStore(path, embedder, update_distance=0,
                               merge_distance=threshold, merger=merge) as store:
            for index in range(count):
                await store.remember(str(index))
            actual = await store.remember("7")
            print(f"{count} existing rows: expected merge with #1; "
                  f"got {actual.op} with nearest #{actual.neighbor_id}, "
                  f"distance {actual.distance:.12f}")
            decisions.append(actual)
    return (not approved.problems and decisions[0].op == "merge"
            and decisions[1].op == "add" and decisions[1].neighbor_id == 1)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        result = asyncio.run(check(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(result)
