"""The OpenAI adapter turns mapping keys into a stored vector."""
import asyncio
from contextlib import closing
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder

logging.getLogger("vector_memory").disabled = True


class OfflineEndpointEmbedder(OpenAIEmbedder):
    """Use the inherited adapter with an entirely local reply object."""

    def __init__(self):
        # The optional client interface is the same one used by the adapter tests.
        self.embeddings = self
        super().__init__("malformed", dimensions=2, client=self)

    async def create(self, *, model, input, dimensions):
        malformed = {1: 0.0, 0: 1.0}
        return SimpleNamespace(data=[
            SimpleNamespace(index=i, embedding=malformed) for i in range(len(input))
        ])


async def run(path):
    backup = HashingEmbedder(8, name="backup")
    chain = EmbedderChain([OfflineEndpointEmbedder(), backup])
    async with MemoryStore(str(path), chain) as store:
        decision = await store.remember("Pizza delivery ends at midnight.")
    with closing(sqlite3.connect(path)) as conn:
        [row] = conn.execute("SELECT model_id, dims, hex(vector) FROM memories").fetchall()
    print(f"Expected malformed mapping to fail, using {backup.model_id} with 8 numbers.")
    print(f"Got decision stamp {decision.model_id}; stored (stamp, dims, vector hex) {row}.")
    return decision.model_id != backup.model_id or row[:2] != (backup.model_id, 8)


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder / "memory.db")))
finally:
    shutil.rmtree(folder)
