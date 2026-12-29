"""A SQLite trigger declines a row and remember reports it as stored."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def run(folder):
    path = folder / "memory.db"
    async with MemoryStore(path, HashingEmbedder()) as store:
        first = await store.remember("A retained fact")
        with closing(sqlite3.connect(path)) as writer:
            writer.execute("""
                CREATE TRIGGER skip_private_notes
                BEFORE INSERT ON memories
                WHEN NEW.text LIKE 'private:%'
                BEGIN
                    SELECT RAISE(IGNORE);
                END
            """)
        try:
            decision = await store.remember("private: inventory code")
        except Exception as exc:
            print(f"Expected: no successful add for an ignored insert; got {type(exc).__name__}: {exc}")
            return 0
        with closing(sqlite3.connect(path)) as reader:
            rows = reader.execute("SELECT id, text FROM memories ORDER BY id").fetchall()
        print("Expected: no successful add for an ignored insert")
        print(f"Got: {decision.op} #{decision.memory_id} for {decision.text!r}; SQLite rows {rows!r}")
        return int(decision.op == "add" and rows == [(first.memory_id, first.text)])


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
