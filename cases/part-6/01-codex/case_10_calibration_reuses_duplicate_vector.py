"""Calibration measures an explicit repeated text with only one embedding."""
import asyncio
from collections import Counter
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Variable:
    model_id = "variable@3"

    def __init__(self):
        self.calls = Counter()

    async def embed(self, texts, kind):
        result = []
        for text in texts:
            self.calls[text] += 1
            if text == "repeated fact":
                vector = [1.0, 0.0, 0.0] if self.calls[text] % 2 else [0.0, 1.0, 0.0]
            else:
                vector = {
                    "base": [1.0, 0.0, 0.0],
                    "paraphrase": [0.8, 0.6, 0.0],
                    "unrelated": [-1.0, 0.0, 0.0],
                }[text]
            result.append(vector)
        return result


async def run(path):
    embedder = Variable()
    report = await calibrate(
        embedder,
        duplicates=[("repeated fact", "repeated fact")],
        paraphrases=[("base", "paraphrase")],
        unrelated=[("base", "unrelated")],
        update_distance=0.1,
        merge_distance=0.5,
    )
    verdict = report.report().splitlines()[-1]
    measured = report.distances["duplicates"][0][2]
    print("Expected calibration to measure both sides of the duplicate and reject update_distance=0.1.")
    print(f"Got {embedder.calls['repeated fact']} embedding(s) of the repeated text, "
          f"duplicate distance {measured}, {verdict}.")
    async with MemoryStore(str(path), Variable(), update_distance=0.1, merge_distance=0.5) as store:
        first = await store.remember("repeated fact")
        second = await store.remember("repeated fact")
        count = (await store.stats())["active"]
    print(f"Store on the same pair and thresholds: {first.op}, {second.op}, distance {second.distance}, {count} rows.")
    return not report.problems and second.op == "add" and count == 2


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder / "memory.db")))
finally:
    shutil.rmtree(folder)
