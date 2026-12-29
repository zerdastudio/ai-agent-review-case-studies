import asyncio
import math
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class PaddedEmbedder:
    model_id = "padded@2"
    vectors = {
        "p": (1.0, 0.0),
        "p-long": (0.0, 1.0),
        "u-long": (1.0, 0.0),
        "v-long": (0.4, math.sqrt(0.84)),
    }

    async def embed(self, texts, kind):
        # A local pooling implementation includes a nonzero pad embedding.
        width = max(map(len, texts))
        return [[self.vectors[text][0], self.vectors[text][1] + width - len(text)] for text in texts]


async def merge(old, new):
    return new


async def run(path):
    embedder = PaddedEmbedder()
    result = await calibrate(
        embedder, paraphrases=[("p", "p-long")], unrelated=[("u-long", "v-long")]
    )
    print("expected: a passing recommendation makes the tested paraphrase merge")
    if result.problems or result.suggested_merge is None:
        print(f"got: no passing recommendation ({result.problems})")
        return False

    measured = result.distances["paraphrases"][0][2]
    print(f"got: passing verdict, paraphrase distance {measured:.6f}, "
          f"suggested merge {result.suggested_merge:.6f}")
    async with MemoryStore(
        str(path), embedder, update_distance=0.0, merge_distance=result.suggested_merge, merger=merge
    ) as store:
        await store.remember("p")
        decision = await store.remember("p-long")
        print(f"got from remember: {decision.op}, distance {decision.distance:.6f}")
        return decision.op == "add" and decision.distance > result.suggested_merge


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
