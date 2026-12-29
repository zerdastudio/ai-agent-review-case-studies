import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"
    vectors = {"": [1.0, 0.0], "invoice": [1.0, 0.0], "garden": [0.0, 1.0]}

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(folder):
    embedder = Embedder()
    blank = "   "
    async with vm.MemoryStore(folder / "memory.db", embedder) as store:
        try:
            await store.remember(blank)
        except ValueError as error:
            print("Store rejects the calibration text:", error)
        else:
            return False
    print("Expected: calibration refuses a pair containing a text the store rejects")
    try:
        result = await vm.calibrate(
            embedder,
            paraphrases=[(blank, "invoice")],
            unrelated=[("invoice", "garden")],
        )
    except (ValueError, vm.EmbeddingError) as error:
        print("Got:", type(error).__name__, error)
        return False

    print("Got: suggested_merge =", result.suggested_merge)
    print(result.report().splitlines()[-1])
    return result.discriminates and not result.problems and result.suggested_merge is not None


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
