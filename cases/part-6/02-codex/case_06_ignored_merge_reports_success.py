"""An ignored SQLite UPDATE is treated as a successful merge."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Embedder:
    model_id = "offline@2"

    async def embed(self, texts, kind):
        table = {"existing": [1.0, 0.0], "detail": [0.8, 0.6], "combined": [1.0, 0.0]}
        return [table[text] for text in texts]


async def merge(old, new):
    return "combined"


async def reproduce(folder):
    path = str(folder / "memory.db")
    async with vm.MemoryStore(path, Embedder(), merger=merge) as store:
        first = await store.remember("existing")
        with closing(sqlite3.connect(path)) as db:
            db.execute("""
                CREATE TRIGGER protect_text BEFORE UPDATE OF text ON memories
                WHEN OLD.text = 'existing'
                BEGIN SELECT RAISE(IGNORE); END
            """)
        try:
            decision = await store.remember("detail")
        except (sqlite3.DatabaseError, ValueError, RuntimeError) as error:
            decision = None
            outcome = type(error).__name__
        else:
            outcome = (decision.op, decision.text)
        row = await store.get(first.memory_id)
        history = await store.history(first.memory_id)
    print("Expected: a merge decision matching stored text, or a failed write with no history entry")
    print(f"Got: {outcome}; stored text: {row['text']!r}; history: "
          f"{[(event['text'], event['reason']) for event in history]}")
    return decision is not None and decision.op == "merge" and decision.text != row["text"] and bool(history)


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(asyncio.run(reproduce(folder))))
    finally:
        shutil.rmtree(folder)
