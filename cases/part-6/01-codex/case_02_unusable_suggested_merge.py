"""Applying the only suggested threshold can make MemoryStore refuse to open."""
import asyncio
import math
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Nearby:
    model_id = "nearby@2"

    async def embed(self, texts, kind):
        cosines = {"base": 1.0, "paraphrase": 0.96, "unrelated": 0.88}
        return [[cosines[t], math.sqrt(1 - cosines[t] ** 2)] for t in texts]


async def merge(old, new):
    return old


async def run(folder):
    embedder = Nearby()
    groups = {"paraphrases": [("base", "paraphrase")], "unrelated": [("base", "unrelated")]}
    result = await calibrate(embedder, **groups)
    settings = {}
    for line in result.report().splitlines():
        if line.startswith("suggested "):
            name, value = line.removeprefix("suggested ").split(":")
            settings[name] = float(value)
    checked = await calibrate(embedder, **groups, **settings)
    print("Expected the printed threshold settings to work as MemoryStore arguments.")
    print(f"Got settings {settings}, calibration problems on recheck: {checked.problems}")
    try:
        async with MemoryStore(str(folder / "suggested.db"), embedder, merger=merge, **settings):
            observed = "opened"
    except ValueError as exc:
        observed = f"ValueError: {exc}"
    print(f"MemoryStore with the printed settings: {observed}")

    # The measured model is usable with thresholds in the valid interval.
    operations = []
    for text in ("unrelated", "paraphrase"):
        async with MemoryStore(str(folder / f"{text}.db"), embedder, merger=merge,
                               update_distance=0.02, merge_distance=0.08) as store:
            await store.remember("base")
            operations.append((await store.remember(text)).op)
    print(f"Control with update=0.02 and merge=0.08: {operations}")
    assert operations == ["add", "merge"]
    return result.discriminates and not checked.problems and observed != "opened"


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder)))
finally:
    shutil.rmtree(folder)
