"""A SQLite veto leaves a history entry for a merge that never modified its row."""
import asyncio
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory as vm


class Endpoint:
    model_id = "table@2"

    async def embed(self, texts, kind):
        table = {"original": [1.0, 0.0], "addition": [0.8, 0.6], "original and addition": [0.9, 0.4]}
        return [table[text] for text in texts]


async def merge(old, new):
    return f"{old} and {new}"


async def reproduce(folder):
    path = str(Path(folder) / "memory.db")
    async with vm.MemoryStore(path, Endpoint(), merger=merge) as store:
        mid = (await store.remember("original")).memory_id
        conn = sqlite3.connect(path)
        try:
            conn.execute("""
                CREATE TRIGGER veto_replacement BEFORE UPDATE OF text ON memories
                BEGIN SELECT RAISE(IGNORE); END
            """)
        finally:
            conn.close()

        try:
            result = await store.remember("addition")
            decision = (result.op, result.text)
        except Exception as exc:
            decision = type(exc).__name__

    # Reopen the file to check which changes were actually committed.
    async with vm.MemoryStore(path, Endpoint()) as store:
        stored = (await store.get(mid))["text"]
        historical = [row["text"] for row in await store.history(mid)]
    print("expected rejected merge to report a failure and leave history empty")
    print(f"got decision: {decision}; persisted text: {stored!r}; persisted history: {historical}")
    return decision == ("merge", "original and addition") and stored == "original" and historical == ["original"]


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        defect = asyncio.run(reproduce(folder))
    finally:
        shutil.rmtree(folder)
    raise SystemExit(1 if defect else 0)
