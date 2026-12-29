"""The calibration API certifies a threshold using a text the store will never embed."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class FixedEmbedder:
    model_id = "fixed@2"

    async def embed(self, texts, kind):
        table = {
            "": [1.0, 0.0],
            "Terms of payment": [0.8, 0.6],
            "Office hours": [0.0, 1.0],
        }
        return [table[text] for text in texts]


async def run(folder):
    embedder = FixedEmbedder()
    blank = " \t\n"
    try:
        result = await calibrate(
            embedder,
            paraphrases=[(blank, "Terms of payment")],
            unrelated=[(blank, "Office hours")],
        )
    except ValueError as exc:
        print(f"Expected: calibration refuses a blank member of its only pairs; got {exc}")
        return 0
    async with MemoryStore(folder / "memory.db", embedder) as store:
        try:
            await store.remember(blank)
            store_result = "accepted"
        except ValueError as exc:
            store_result = str(exc)
    suggestion = result.suggested_merge
    displayed = "none" if suggestion is None else f"{suggestion:.3f}"
    print("Expected: calibration rejects the blank text and gives no threshold")
    print(f"Got: {result.report().splitlines()[-1]}, suggested merge {displayed}; "
          f"remember says: {store_result}")
    return int(result.discriminates and not result.problems and result.suggested_merge is not None
               and store_result != "accepted")


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
