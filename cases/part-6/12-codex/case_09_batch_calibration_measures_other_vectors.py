"""Batch-wide quantization makes calibration approve a threshold that fails in remember."""
import asyncio
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class QuantizedEmbedder:
    model_id = "batch-quantized@2"

    async def embed(self, texts, kind):
        table = {
            "original": [1.0, 0.0],
            "paraphrase": [1.0, 0.2],
            "unrelated strong signal": [100.0, 14.0],
        }
        features = [table[text] for text in texts]
        scale = max(abs(value) for vector in features for value in vector) / 127
        return [[round(value / scale) * scale for value in vector] for vector in features]


async def merge(old, new):
    return old


async def reproduce(folder):
    endpoint = QuantizedEmbedder()
    result = await vm.calibrate(endpoint, paraphrases=[("original", "paraphrase")],
                                unrelated=[("original", "unrelated strong signal")])
    suggestion = result.suggested_merge
    if result.problems or suggestion is None:
        print(f"expected calibration to recognize incompatible storage distances; got {result.problems}")
        return False

    async with vm.MemoryStore(str(Path(folder) / "memory.db"), endpoint, update_distance=0,
                              merge_distance=suggestion, merger=merge) as store:
        await store.remember("original")
        decision = await store.remember("paraphrase")

    measured = result.distances["paraphrases"][0][2]
    print(f"calibrated paraphrase distance: {measured:.6f}; suggested merge: {suggestion:.6f}")
    print("expected store decision with suggested threshold: merge")
    print(f"got: {decision.op}; store distance: {decision.distance:.6f}")
    return decision.op == "add" and measured < suggestion <= decision.distance


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
