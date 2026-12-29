"""Calibration embeds in a different context from the store's singleton calls."""
import asyncio
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore, calibrate


class ContextualModel:
    """An offline model with context-sensitive disambiguation."""

    model_id = "contextual@2"

    async def embed(self, texts, kind):
        # The word "bass" is disambiguated by a fish-related phrase in the
        # input batch; without that context it matches the instrument.
        context = "bass swam upstream" in texts
        vectors = {
            "bass": [1.0, 0.0] if context else [0.0, 1.0],
            "bass swam upstream": [1.0, 0.0],
            "fish swims upstream": [0.8, 0.6],
            "bass guitar": [0.0, 1.0],
            "bass; bass guitar": [0.0, 1.0],
        }
        return [vectors[text] for text in texts]


async def merge(old, new):
    return f"{old}; {new}"


async def exercise(folder):
    model = ContextualModel()
    pairs = {
        "paraphrases": [("bass swam upstream", "fish swims upstream")],
        "unrelated": [("bass", "bass guitar")],
    }
    result = await calibrate(model, **pairs)
    threshold = result.suggested_merge
    print("Expected: a rejected calibration or an add for the unrelated pair")
    print(f"Got: calibrated unrelated distance {result.worst('unrelated', min)}, "
          f"suggested merge threshold {threshold}, problems {result.problems}")
    if threshold is None or result.problems:
        return False

    async with MemoryStore(
        str(folder / "memory.db"), model, update_distance=0.0,
        merge_distance=threshold, merger=merge,
    ) as store:
        await store.remember("bass")
        outcome = await store.remember("bass guitar")
        print(f"Store at the suggested threshold: {outcome.op}, distance {outcome.distance}")
    return result.discriminates and outcome.op == "merge" and outcome.distance == 0.0


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(exercise(folder))))
    finally:
        shutil.rmtree(folder)
