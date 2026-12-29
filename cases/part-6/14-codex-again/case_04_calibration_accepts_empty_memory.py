import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Model:
    model_id = "model@2"
    vectors = {"": [1.0, 0.0], "fact": [0.8, 0.6], "different": [0.0, 1.0]}

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(folder):
    model = Model()
    pairs = {"paraphrases": [("  ", "fact")], "unrelated": [("  ", "different")]}
    try:
        result = await calibrate(model, **pairs)
    except ValueError as exc:
        print(f"Expected: calibration rejects an empty memory\nGot: {type(exc).__name__}: {exc}")
        return False
    suggestion = result.suggested_merge
    threshold = f"{suggestion:.3f}" if suggestion is not None else "None"
    print("Expected: no calibration verdict or threshold for pairs containing an empty memory")
    print(f"Got: separates={result.discriminates}, merge={threshold}, problems={result.problems}")
    async with MemoryStore(str(folder / "memory.db"), model) as memory:
        try:
            await memory.remember("  ")
        except ValueError as exc:
            print(f"Store on the same text: {type(exc).__name__}: {exc}")
            return result.discriminates and not result.problems and suggestion is not None
    return False


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
