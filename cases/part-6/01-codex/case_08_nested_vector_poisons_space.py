"""One matrix-shaped value from a custom chain poisons the entire stamped space."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import DOCUMENT, EmbedderChain, EmbeddingError, MemoryStore


class LocalEmbedder:
    model_id = "local@2"

    async def embed(self, texts, kind):
        table = {
            "matrix": [[1.0, 0.0], [0.0, 1.0]],
            "ordinary": [1.0, 0.0],
        }
        return [table[text] for text in texts]


class LocalChain(EmbedderChain):
    """A transparent adapter of the same form as OwnChain in the store tests."""

    async def embed_from(self, texts, kind=DOCUMENT, known=None):
        return await self.embedders[0].embed(texts, kind), self.primary, 0


async def run(path):
    embedder = LocalEmbedder()
    async with MemoryStore(str(path), LocalChain([embedder])) as store:
        print("Expected the nested vector to be refused and the space to remain usable.")
        try:
            decision = await store.remember("matrix")
        except (EmbeddingError, ValueError) as exc:
            decision = None
            print(f"Got rejection: {type(exc).__name__}: {exc}")
        else:
            print(f"Got Decision(op={decision.op!r}, id={decision.memory_id}).")
        with closing(sqlite3.connect(path)) as conn:
            rows = conn.execute("SELECT text, dims, length(vector) FROM memories").fetchall()
        print(f"SQLite (text, dimensions, bytes): {rows}")
        try:
            insert = (await store.remember("ordinary")).op
        except (EmbeddingError, ValueError) as exc:
            insert = type(exc).__name__
        try:
            recall = [hit.text for hit in await store.recall("ordinary")]
        except (EmbeddingError, ValueError) as exc:
            recall = type(exc).__name__
        print(f"Got ordinary two-dimensional insert: {insert}, recall: {recall}")
    return decision is not None and (insert != "add" or recall != ["ordinary"])



folder = Path(tempfile.mkdtemp())
try:
    sys.exit(asyncio.run(run(folder / "memory.db")))
finally:
    shutil.rmtree(folder)
