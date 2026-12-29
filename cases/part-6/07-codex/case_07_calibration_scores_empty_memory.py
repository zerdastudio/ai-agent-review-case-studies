"""Direct calibration can approve distances involving a text the store rejects."""

import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class SmallEmbedder:
    model_id = "offline@2"
    vectors = {"": [1.0, 0.0], "invoice payable": [0.8, 0.6], "warehouse flooded": [0.0, 1.0]}

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def run(folder):
    embedder = SmallEmbedder()
    groups = {
        "paraphrases": [("invoice payable", " \t ")],
        "unrelated": [("invoice payable", "warehouse flooded")],
    }
    try:
        report = await calibrate(embedder, **groups)
        result = report.report().splitlines()[-1]
    except ValueError:
        result = "invalid pair rejected"

    async with MemoryStore(str(folder / "memory.db"), embedder) as store:
        try:
            await store.remember(groups["paraphrases"][0][1])
            accepts_blank = True
        except ValueError:
            accepts_blank = False

    print("Expected calibration to reject the pair containing blank text")
    print(f"Got {result!r}; the store accepts blank text: {accepts_blank}")
    return result == "verdict: the model separates them" and not accepts_blank


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(int(failed))
