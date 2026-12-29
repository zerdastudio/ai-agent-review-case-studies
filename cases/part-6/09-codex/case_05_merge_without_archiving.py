"""A SQLite trigger can skip the history INSERT while the store commits the merge."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


OLD = "The client uses metric units."
NEW = "The client's timestamps use 24-hour time."
MERGED = "Use metric units and 24-hour times for this client."


class TableEmbedder:
    model_id = "table@2"

    async def embed(self, texts, kind):
        table = {OLD: [1.0, 0.0], NEW: [0.8, 0.6], MERGED: [0.9, 0.1]}
        return [table[text] for text in texts]


async def merge(old, new):
    return MERGED


async def reproduce(folder):
    db = str(folder / "memory.db")
    async with MemoryStore(db, TableEmbedder(), merger=merge) as store:
        first = await store.remember(OLD)
        with closing(sqlite3.connect(db)) as conn:
            conn.execute("""
                CREATE TRIGGER skip_archive BEFORE INSERT ON history
                BEGIN SELECT RAISE(IGNORE); END
            """)
        try:
            op = (await store.remember(NEW)).op
        except sqlite3.Error:
            op = "SQLite error"
        current = (await store.get(first.memory_id))["text"]
        versions = [version["text"] for version in await store.history(first.memory_id)]

    print("Expected: a merge with the old text in history, or the original row left intact.")
    print(f"Got: operation={op!r}, current={current!r}, history={versions!r}.")
    return current == MERGED and OLD not in versions


folder = Path(tempfile.mkdtemp())
try:
    defect = asyncio.run(reproduce(folder))
finally:
    shutil.rmtree(folder)
raise SystemExit(int(defect))
