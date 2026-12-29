import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Embedder:
    model_id = "fixed@2"
    vectors = {
        "": [1.0, 0.0],
        "invoice is unpaid": [0.8, 0.6],
        "release is ready": [0.0, 1.0],
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(path):
    embedder = Embedder()
    empty = " \t "
    async with MemoryStore(str(path), embedder) as store:
        try:
            stored = (await store.remember(empty)).op
        except ValueError as error:
            stored = f"ValueError: {error}"
    print(f"Store on the paraphrase input: {stored}")
    print("Expected: calibration cannot approve a threshold with no storable paraphrase pair.")
    try:
        result = await calibrate(
            embedder,
            paraphrases=[(empty, "invoice is unpaid")],
            unrelated=[("invoice is unpaid", "release is ready")],
        )
    except ValueError as error:
        print(f"Got: ValueError: {error}")
        return False

    print(f"Got: {result.report().splitlines()[-1]}, suggested merge={result.suggested_merge:.3f}"
          if result.suggested_merge is not None else f"Got: {result.report().splitlines()[-1]}")
    return stored.startswith("ValueError:") and result.discriminates and not result.problems


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
