"""A partial same-stamp reembed leaves a populated space that recall refuses."""
import asyncio
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, MemoryStore


class UpgradedModel:
    model_id = "provider@native"
    positions = {"alpha fact": 0, "beta fact": 1, "gamma fact": 2}

    def __init__(self):
        self.size = 3
        self.remaining_document_calls = None

    async def embed(self, texts, kind):
        if kind == "document" and self.remaining_document_calls is not None:
            if self.remaining_document_calls == 0:
                raise ConnectionError("document endpoint temporarily unavailable")
            self.remaining_document_calls -= 1
        return [
            [float(i == self.positions[text]) for i in range(self.size)]
            for text in texts
        ]


async def reproduce(folder):
    model = UpgradedModel()
    path = folder / "memory.db"
    async with MemoryStore(str(path), model) as store:
        for text in model.positions:
            await store.remember(text)
        model.size = 4
        model.remaining_document_calls = 2  # one size probe, then one committed row
        try:
            await store.reembed(model, batch=1)
        except EmbeddingError:
            pass
        model.remaining_document_calls = None

        connection = sqlite3.connect(path)
        try:
            spaces = connection.execute(
                "SELECT dims, count(*) FROM memories WHERE status = 'active' GROUP BY dims ORDER BY dims"
            ).fetchall()
            moved = connection.execute(
                "SELECT text FROM memories WHERE dims = 4 AND status = 'active' ORDER BY id"
            ).fetchall()
        finally:
            connection.close()
        expected = [row[0] for row in moved]
        print(f"Expected recall in the 4-number space to find {expected}; file spaces: {spaces}")
        try:
            result = [hit.text for hit in await store.recall("alpha fact")]
        except EmbeddingError as error:
            result = type(error).__name__
        print(f"Got {result!r}")
        return expected == ["alpha fact"] and spaces == [(3, 2), (4, 1)] and result != expected


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
