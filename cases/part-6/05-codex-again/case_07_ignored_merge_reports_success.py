import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class Embedder:
    model_id = "fixed@2"
    vectors = {
        "invoices are due": [1.0, 0.0],
        "invoices are due in 30 days": [0.8, 0.6],
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def merge(old, new):
    return new


async def reproduce(path):
    old = "invoices are due"
    new = "invoices are due in 30 days"
    async with MemoryStore(str(path), Embedder(), merger=merge) as store:
        first = await store.remember(old)
        conn = sqlite3.connect(path)
        try:
            conn.execute(
                "CREATE TRIGGER skip_merge BEFORE UPDATE OF text ON memories "
                "BEGIN SELECT RAISE(IGNORE); END"
            )
            conn.commit()
        finally:
            conn.close()

        try:
            decision = await store.remember(new)
            result = (decision.op, decision.text)
        except Exception as error:
            result = type(error).__name__
        persisted = (await store.get(first.memory_id))["text"]
        history = [entry["text"] for entry in await store.history(first.memory_id)]

    print(f"Expected: a merge reporting {new!r} stores that text; a skipped merge leaves no history.")
    print(f"Got: decision={result!r}, stored={persisted!r}, history={history!r}.")
    return result == ("merge", new) and persisted == old and history == [old]


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        found = asyncio.run(reproduce(folder / "memory.db"))
    finally:
        shutil.rmtree(folder)
    sys.exit(1 if found else 0)
