"""A SQLite row skipped by a trigger still counts as a successful move."""
import asyncio
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def reproduce(folder):
    path = folder / "memory.db"
    previous = HashingEmbedder(name="old")
    new = HashingEmbedder(name="new")
    async with MemoryStore(str(path), previous) as store:
        await store.remember("keep apple")
        await store.remember("move river")
        connection = sqlite3.connect(path)
        try:
            connection.execute("""
                CREATE TRIGGER keep_pinned_embedding
                BEFORE UPDATE OF model_id ON memories
                WHEN OLD.text = 'keep apple'
                BEGIN
                    SELECT RAISE(IGNORE);
                END
            """)
            connection.commit()
        finally:
            connection.close()
        try:
            changed = await store.reembed(new)
        except (EmbeddingError, sqlite3.Error) as error:
            print("Expected a count of rows changed or a write error")
            print(f"Got write error: {error}")
            return False
        connection = sqlite3.connect(path)
        try:
            actual = dict(connection.execute(
                "SELECT model_id, COUNT(*) FROM memories WHERE status = 'active' GROUP BY model_id ORDER BY model_id"
            ))
        finally:
            connection.close()
        print(f"Expected count to match moved rows in SQLite: {actual.get(new.model_id, 0)}")
        print(f"Got count {changed}; file spaces: {actual}")
        return actual == {new.model_id: 1, previous.model_id: 1} and changed != actual[new.model_id]


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
