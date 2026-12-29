"""Float32 unit-length rounding can make an exact duplicate rank second."""
import asyncio
from contextlib import closing
import math
from pathlib import Path
import shutil
import sqlite3
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, MemoryStore

EXACT = "Depot A closes on Friday"
NEAR = "Depot B closes on Friday"


class Model:
    def __init__(self, model_id, vectors):
        self.model_id = model_id
        self.vectors = vectors

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def run(folder):
    old = Model("original@2", {EXACT: [1.0, 0.0], NEAR: [0.0, 1.0]})
    new = Model("replacement@2", {EXACT: [1.0, 1.0], NEAR: [1.0, 1.0001]})
    path = str(folder / "memory.db")

    # A single-row recall already mismeasures the zero distance.
    async with MemoryStore(str(folder / "one.db"), new) as single:
        await single.remember(EXACT)
        [only] = await single.recall(EXACT)

    async with MemoryStore(path, old) as store:
        first = await store.remember(EXACT)
        await store.remember(NEAR)
        assert await store.reembed(new) == 2
        store.chain = EmbedderChain([new])
        with closing(sqlite3.connect(path)) as db:
            vectors = [struct.unpack("=2f", blob) for blob, in db.execute(
                "SELECT vector FROM memories ORDER BY id"
            )]
        angles = [math.atan2(y, x) for x, y in vectors]
        true_distances = [1.0 - math.cos(angle - angles[0]) for angle in angles]
        hits = await store.recall(EXACT, k=2)
        decision = await store.remember(EXACT)

    print(f"Expected distances from stored directions: {true_distances}")
    print(f"Single-row distance to the identical vector: {only.distance}")
    print(f"Got ranked (id, distance): {[(hit.id, hit.distance) for hit in hits]}")
    print(f"Expected update of #{first.memory_id}; got {decision.op} of #{decision.memory_id}")
    return int(
        true_distances[0] < true_distances[1]
        and only.distance > 0.0
        and decision.op == "update"
        and decision.memory_id != first.memory_id
    )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
