import asyncio
import logging
import shutil
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore

logging.getLogger("vector_memory").addHandler(logging.NullHandler())


class Primary:
    model_id = "primary@2"

    async def embed(self, texts, kind):
        return [
            np.array([1.0, 0.0]) if text == "Invoice approved"
            else np.array([complex(1.0, np.inf), 0.0])
            for text in texts
        ]


async def run(path):
    backup = HashingEmbedder(8, name="backup")
    async with MemoryStore(str(path), EmbedderChain([Primary(), backup])) as store:
        first = await store.remember("Invoice approved")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            decision = await store.remember("Database restored")
        row = await store.get(first.memory_id)
        active = (await store.stats())["active"]
        print("expected: add via backup@8, 2 active memories, original confidence 0.50")
        print(f"got: {decision.op} via {decision.model_id}, {active} active memory, "
              f"original confidence {row['confidence']:.2f}")
        for warning in caught:
            print(f"got warning: {warning.message}")
        return (
            decision.op == "update" and decision.model_id == "primary@2"
            and active == 1 and row["confidence"] > .5
        )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
