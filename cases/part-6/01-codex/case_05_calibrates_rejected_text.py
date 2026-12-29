"""Calibration declares separation using a paraphrase that cannot be stored."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Fixed:
    model_id = "fixed@2"

    async def embed(self, texts, kind):
        return [[0.0, 1.0] if text == "unrelated fact" else [1.0, 0.0] for text in texts]


async def run(path):
    embedder = Fixed()
    async with MemoryStore(str(path), embedder) as store:
        try:
            await store.remember("   ")
        except ValueError as exc:
            print(f"Store on the same text: ValueError: {exc}")
        else:
            raise AssertionError("The blank text should be rejected by the store")

    print("Expected no success verdict without a usable paraphrase pair.")
    try:
        result = await calibrate(
            embedder,
            paraphrases=[("   ", "a fact")],
            unrelated=[("a fact", "unrelated fact")],
        )
    except ValueError as exc:
        print(f"Got: ValueError: {exc}")
        return False

    print(f"Got paraphrase distances: {result.distances['paraphrases']}")
    verdict = result.report().splitlines()[-1]
    print(f"Got {verdict} with suggested merge_distance={result.suggested_merge}.")
    return verdict == "verdict: the model separates them"


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder / "memory.db")))
finally:
    shutil.rmtree(folder)
