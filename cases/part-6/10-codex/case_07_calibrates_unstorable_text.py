import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class TextVectors:
    model_id = "table@2"
    vectors = {
        "": [1.0, 0.0],
        "invoice": [0.8, 0.6],
        "deployment": [0.0, 1.0],
        "catering": [1.0, 0.0],
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def reproduce(folder):
    embedder = TextVectors()
    blank = " \t\n"
    try:
        result = await calibrate(
            embedder,
            paraphrases=[(blank, "invoice")],
            unrelated=[("deployment", "catering")],
        )
        verdict = result.report().splitlines()[-1]
        suggestion = result.suggested_merge
    except ValueError as error:
        verdict, suggestion = f"ValueError: {error}", None
    async with MemoryStore(folder / "memory.db", embedder) as store:
        try:
            stored = (await store.remember(blank)).op
        except ValueError as error:
            stored = f"ValueError: {error}"
        active = (await store.stats())["active"]
    return verdict, suggestion, stored, active


folder = Path(tempfile.mkdtemp())
try:
    verdict, suggestion, stored, active = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: a pair containing a blank text cannot support a calibration verdict or a threshold.")
print(f"Got: {verdict!r}, suggested_merge={suggestion}, remember(blank)={stored!r}, active={active}")
sys.exit(1 if verdict == "verdict: the model separates them" and suggestion is not None
         and stored.startswith("ValueError:") and active == 0 else 0)
