"""The only suggested threshold is incompatible with the store's default update threshold."""

import asyncio
import math
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


def vector_at(distance):
    x = 1.0 - distance
    return [x, math.sqrt(1.0 - x * x)]


class SmallEmbedder:
    model_id = "offline@2"
    vectors = {
        "invoice due": [1.0, 0.0],
        "invoice payable": vector_at(0.02),
        "warehouse flooded": vector_at(0.08),
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def merge(old, new):
    return "invoice payable"


async def run(folder):
    embedder = SmallEmbedder()
    groups = {
        "paraphrases": [("invoice due", "invoice payable")],
        "unrelated": [("invoice due", "warehouse flooded")],
    }
    report = await calibrate(embedder, **groups)
    options = {}
    for line in report.report().splitlines():
        if line.startswith("suggested "):
            name, number = line.removeprefix("suggested ").split(":")
            options[name] = float(number)
    print(f"Expected the passing report's suggested options to construct a store: {options!r}")
    try:
        store = MemoryStore(str(folder / "memory.db"), embedder, merger=merge, **options)
    except ValueError as error:
        print(f"Got {report.report().splitlines()[-1]!r}, then {type(error).__name__}: {error}")
        return report.discriminates and not report.problems
    async with store:
        await store.remember("invoice due")
    print("Got a usable store")
    return False


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
