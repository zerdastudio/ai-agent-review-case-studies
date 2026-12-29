import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Model:
    model_id = "table@2"
    vectors = {"": [1.0, 0.0], "office hours": [0.8, 0.6],
               "airport schedule": [0.0, 1.0]}

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(path):
    model = Model()
    async with MemoryStore(path, model) as store:
        try:
            await store.remember("  \t")
        except ValueError as error:
            stored = str(error)
        else:
            stored = "accepted"
    try:
        result = await calibrate(model, paraphrases=[("  \t", "office hours")],
                                 unrelated=[("  \t", "airport schedule")])
    except ValueError as error:
        return stored, str(error), None
    return stored, result.report().splitlines()[-1], result.suggested_merge


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        stored, verdict, suggested = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: no threshold recommendation for pairs using a text the store rejects")
        print(f"got: remember={stored!r}, calibration={verdict!r}, suggested_merge={suggested!r}")
        sys.exit(int(stored == "an empty text is not a memory"
                     and verdict == "verdict: the model separates them" and suggested is not None))
    finally:
        shutil.rmtree(folder)
