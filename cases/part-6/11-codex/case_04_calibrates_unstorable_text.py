"""The Python calibration API approves a pair that the store cannot use."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Model:
    model_id = "table@2"

    async def embed(self, texts, kind):
        table = {
            "": [1.0, 0.0],
            "First fact": [1.0, 0.0],
            "Different fact": [0.0, 1.0],
        }
        return [table[text] for text in texts]


async def merge(old, new):
    return f"{old} {new}"


async def reproduce(folder):
    model = Model()
    blank = " \t "
    print("Expected no passing calibration for a pair that contains an unstorable text")
    try:
        result = await calibrate(
            model,
            paraphrases=[("First fact", blank)],
            unrelated=[("First fact", "Different fact")],
        )
    except ValueError as error:
        print(f"Got calibration rejection: {error}")
        return False

    accepted = bool(result.discriminates and not result.problems and result.suggested_merge is not None)
    print(f"Got calibration passing: {accepted}; suggested merge_distance: {result.suggested_merge}")
    if not accepted:
        return False

    async with MemoryStore(
        str(folder / "memory.db"), model, merge_distance=result.suggested_merge, merger=merge
    ) as store:
        await store.remember("First fact")
        try:
            await store.remember(blank)
        except ValueError as error:
            print(f"The store rejected the calibrated text: {error}")
            return True
    print("The store accepted the calibrated text")
    return False


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
