import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class Vectors:
    model_id = "table@2"
    vectors = {"old": [1.0, 0.0], "new": [0.8, 0.6], "combined": [0.0, 1.0]}

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def merge(old, new):
    return "combined"


async def reproduce(folder):
    path = folder / "memory.db"
    async with MemoryStore(path, Vectors(), merger=merge) as store:
        first = await store.remember("old")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("""
                CREATE TRIGGER ignore_replacement BEFORE UPDATE OF text ON memories
                BEGIN SELECT RAISE(IGNORE); END
            """)
        try:
            decision = await store.remember("new")
            outcome = (decision.op, decision.text)
        except Exception as error:
            outcome = type(error).__name__
        row = await store.get(first.memory_id)
        history = [entry["text"] for entry in await store.history(first.memory_id)]
        return outcome, row["text"], history


folder = Path(tempfile.mkdtemp())
try:
    outcome, stored, history = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)

print("Expected: if SQLite skips the replacement, the store reports an error and history stays empty.")
print(f"Got: decision={outcome!r}, stored={stored!r}, history={history!r}")
sys.exit(1 if (outcome, stored, history) == (("merge", "combined"), "old", ["old"]) else 0)
