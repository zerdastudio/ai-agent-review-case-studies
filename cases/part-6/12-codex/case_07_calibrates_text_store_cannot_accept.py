"""The Python calibration API approves a pair with a non-storable endpoint."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Endpoint:
    model_id = "table@2"

    async def embed(self, texts, kind):
        table = {"": [1.0, 0.0], "fact": [1.0, 0.0], "other fact": [0.0, 1.0]}
        return [table[text] for text in texts]


async def reproduce(folder):
    endpoint = Endpoint()
    pairs = {
        "paraphrases": [(" \t", "fact")],
        "unrelated": [("fact", "other fact")],
    }
    try:
        result = await vm.calibrate(endpoint, **pairs)
        verdict = result.report().splitlines()[-1]
        suggestion = result.suggested_merge
    except (ValueError, vm.EmbeddingError):
        verdict, suggestion = "ValueError", None

    async with vm.MemoryStore(str(Path(folder) / "memory.db"), endpoint) as store:
        try:
            decision = (await store.remember(" \t")).op
        except ValueError:
            decision = "ValueError"

    print("expected calibration to reject a pair the store cannot classify")
    print(f"got calibration: {verdict}; suggested merge: {suggestion}")
    print(f"got remember on the same pair member: {decision}")
    return verdict == "verdict: the model separates them" and suggestion is not None and decision == "ValueError"


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
