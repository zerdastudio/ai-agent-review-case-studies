import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class Embedder:
    model_id = "offline@2"
    vectors = {
        "": [1.0, 0.0],
        "The invoice is due": [0.8, 0.6],
        "The invoice is late": [1.0, 0.0],
        "The backups are complete": [0.0, 1.0],
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def run(path):
    embedder = Embedder()
    paraphrases = [(" \t", "The invoice is due")]
    unrelated = [("The invoice is late", "The backups are complete")]
    print("expected: calibration rejects a pair the store cannot remember")
    try:
        result = await calibrate(embedder, paraphrases=paraphrases, unrelated=unrelated)
    except ValueError as error:
        print(f"got: calibration rejected the pair ({error})")
        return False

    print(f"got: {result.report().splitlines()[-1]}, suggested merge {result.suggested_merge!r}")
    if result.problems or result.suggested_merge is None or not result.discriminates:
        return False
    async with MemoryStore(str(path), embedder, merge_distance=result.suggested_merge) as store:
        try:
            await store.remember(paraphrases[0][0])
        except ValueError as error:
            print(f"got from remember with that threshold: ValueError: {error}")
            return True
    return False


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
