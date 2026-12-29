"""An approved threshold merges the very pair that calibration marks unrelated."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class TableEmbedder:
    model_id = "table@3"

    def __init__(self):
        rng = np.random.default_rng(42)
        self.vectors = dict(zip(("new fact", "first", "unrelated fact", "last"),
                                rng.normal(size=(4, 3)).tolist()))
        self.vectors["extra"] = self.vectors["last"]
        self.vectors["paraphrase one"] = [1.0, 0.0, 0.0]
        self.vectors["paraphrase two"] = [1.0, 0.1, 0.0]

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(folder):
    embedder = TableEmbedder()
    groups = {
        "paraphrases": [("paraphrase one", "paraphrase two")],
        "unrelated": [("unrelated fact", "new fact")],
    }
    measured = await calibrate(embedder, **groups)
    threshold = measured.worst("unrelated", min)
    checked = await calibrate(embedder, **groups, merge_distance=threshold)

    db = str(folder / "memory.db")
    async with MemoryStore(db, embedder, update_distance=0, merge_distance=threshold) as store:
        for name in ("first", "unrelated fact", "last", "extra"):
            assert (await store.remember(name)).op == "add"

    async def merge(old, new):
        return old

    async with MemoryStore(db, embedder, update_distance=0,
                           merge_distance=threshold, merger=merge) as store:
        decision = await store.remember("new fact")

    print("Expected: an approved threshold adds the measured unrelated fact.")
    print(f"Got: calibration problems={checked.problems}, threshold={threshold!r}")
    print(f"Got: store operation={decision.op}, neighbor={decision.neighbor_id}, "
          f"distance={decision.distance!r}")
    return (checked.discriminates and not checked.problems
            and decision.op == "merge" and decision.neighbor_id == 2)


folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
