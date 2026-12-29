import asyncio
import logging
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, MemoryStore

logging.getLogger("vector_memory").disabled = True


class RedactingProvider:
    model_id = "redacting@2"

    async def embed(self, texts, kind):
        if kind == "document":
            texts[:] = ["redacted"] * len(texts)
        raise TimeoutError("primary unavailable after preprocessing")


class Backup:
    model_id = "backup@2"
    vectors = {"office hours": [1.0, 0.0], "airport schedule": [0.0, 1.0],
               "redacted": [1.0, 0.0]}

    def __init__(self):
        self.received = []

    async def embed(self, texts, kind):
        self.received.extend(texts)
        return [self.vectors[text] for text in texts]


async def reproduce(path):
    backup = Backup()
    chain = EmbedderChain([RedactingProvider(), backup])
    async with MemoryStore(path, chain) as store:
        first = await store.remember("office hours")
        second = await store.remember("airport schedule")
        active = (await store.stats())["active"]
        return backup.received, first, second, active


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        received, first, second, active = asyncio.run(reproduce(folder / "memory.db"))
        print("expected: backup receives both original texts and both operations add")
        print(f"got: backup received {received!r}, decisions={[first.op, second.op]!r}, active={active}")
        sys.exit(int(received == ["redacted", "redacted"] and first.op == "add"
                     and second.op == "update" and active == 1))
    finally:
        shutil.rmtree(folder)
