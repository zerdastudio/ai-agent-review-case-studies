import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore

logging.disable(logging.CRITICAL)


class ResizedModel:
    model_id = "model@native"

    def __init__(self):
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def embed(self, texts, kind):
        if texts == ["existing fact"]:
            return [[1.0, 0.0]]
        self.started.set()
        await self.release.wait()
        return [[1.0, 0.0, 0.0] for _ in texts]


async def reproduce(folder):
    model = ResizedModel()
    async with MemoryStore(str(folder / "memory.db"), model) as memory:
        original = await memory.remember("existing fact")
        pending = asyncio.create_task(memory.remember("new fact"))
        await model.started.wait()
        try:
            await memory.forget(original.memory_id)
            active_before_reply = (await memory.stats())["active"]
        finally:
            model.release.set()
        try:
            outcome = (await pending).op
        except EmbeddingError as exc:
            outcome = f"{type(exc).__name__}: {exc}"
        active_after_reply = (await memory.stats())["active"]
        print("Active rows before the provider returned:", active_before_reply)
        print("Expected: add with one active row, because the stamp is now empty")
        print(f"Got: {outcome}; active rows={active_after_reply}")
        return active_before_reply == 0 and active_after_reply == 0 and outcome.startswith("EmbeddingError:")


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(asyncio.wait_for(reproduce(folder), timeout=5))))
    finally:
        shutil.rmtree(folder)
