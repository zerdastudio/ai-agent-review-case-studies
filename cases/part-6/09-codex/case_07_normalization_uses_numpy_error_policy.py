"""A usable finite vector fails after validation under NumPy's underflow policy."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class SmallComponent:
    model_id = "small-component@2"

    async def embed(self, texts, kind):
        return [[1.0, 1e-50] for _ in texts]


async def reproduce(folder):
    embedder = SmallComponent()
    async with MemoryStore(str(folder / "strict.db"), embedder) as store:
        with np.errstate(under="raise"):
            try:
                result = (await store.remember("A usable direction.")).op
            except FloatingPointError as error:
                result = f"{type(error).__name__}: {error}"
        count = (await store.stats())["active"]

    async with MemoryStore(str(folder / "control.db"), embedder) as control:
        usual = (await control.remember("A usable direction.")).op

    print("Expected: add with a finite vector whose first component is 1.0.")
    print(f"Got: under='raise' produced {result}, active={count}; default produced {usual}.")
    return result.startswith("FloatingPointError:") and count == 0 and usual == "add"


folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
