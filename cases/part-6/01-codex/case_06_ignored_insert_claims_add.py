"""A SQLite write skipped by a trigger is reported as an add under another row's ID."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class Fixed:
    model_id = "fixed@2"

    async def embed(self, texts, kind):
        return [[1.0, 0.0] if text == "existing" else [0.0, 1.0] for text in texts]


async def run(path):
    async with MemoryStore(str(path), Fixed()) as store:
        first = await store.remember("existing")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("""
                CREATE TRIGGER skip_blocked_text BEFORE INSERT ON memories
                WHEN NEW.text = 'blocked'
                BEGIN SELECT RAISE(IGNORE); END
            """)
        print("Expected a failed or skipped insert, without an add decision.")
        try:
            decision = await store.remember("blocked")
        except Exception as exc:
            print(f"Got {type(exc).__name__}: {exc}")
            return False
        with closing(sqlite3.connect(path)) as conn:
            rows = conn.execute("SELECT id, text FROM memories ORDER BY id").fetchall()
        assert rows == [(first.memory_id, "existing")]
        row_id, text = rows[0]
        print(f"Got Decision(op={decision.op!r}, id={decision.memory_id}, text={decision.text!r}).")
        print(f"SQLite row {row_id} still has text {text!r}; active count: {len(rows)}.")
        return decision.op == "add" and decision.memory_id == first.memory_id and decision.text != text


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder / "memory.db")))
finally:
    shutil.rmtree(folder)
