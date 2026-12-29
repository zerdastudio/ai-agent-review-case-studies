import asyncio
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import MemoryStore


class Embedder:
    model_id = "offline@2"
    vectors = {
        "Deploy Friday": [1.0, 0.0],
        "Deploy Friday at noon": [0.8, 0.6],
    }

    async def embed(self, texts, kind):
        return [self.vectors[text] for text in texts]


async def merge(old, new):
    return new


async def run(path):
    async with MemoryStore(str(path), Embedder(), merger=merge) as store:
        first = await store.remember("Deploy Friday")
        db = sqlite3.connect(path)
        try:
            db.execute("""
                CREATE TRIGGER protect_text BEFORE UPDATE OF text ON memories
                BEGIN SELECT RAISE(IGNORE); END
            """)
        finally:
            db.close()
        try:
            decision = await store.remember("Deploy Friday at noon")
            reported = (decision.op, decision.text)
        except Exception as error:
            reported = type(error).__name__
        row = await store.get(first.memory_id)
        history = [item["text"] for item in await store.history(first.memory_id)]
        print("expected: if the row stays 'Deploy Friday', no successful merge and no history entry")
        print(f"got decision: {reported!r}")
        print(f"got stored text and history: {row['text']!r}, {history!r}")
        return (
            reported == ("merge", "Deploy Friday at noon")
            and row["text"] == "Deploy Friday" and history == ["Deploy Friday"]
        )


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        raise SystemExit(int(asyncio.run(run(folder / "memory.db"))))
    finally:
        shutil.rmtree(folder)
