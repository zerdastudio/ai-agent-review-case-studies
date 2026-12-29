"""A matrix returned as a single vector is stored with a misleading width."""
import asyncio
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbedderChain, EmbeddingError, MemoryStore


class Model:
    model_id = "custom@2"

    async def embed(self, texts, kind):
        if kind == QUERY:
            return [[1.0, 0.0] for _ in texts]
        return [[[1.0, 0.0], [0.0, 1.0]] for _ in texts]


class Router(EmbedderChain):
    """Route directly to the configured model and preserve its response."""
    async def embed_from(self, texts, kind, known=None):
        vectors = await self.embedders[0].embed(texts, kind)
        return vectors, self.primary, 0


async def run(folder):
    path = str(folder / "memory.db")
    async with MemoryStore(path, Router([Model()])) as store:
        try:
            write = (await store.remember("A malformed embedding")).op
        except EmbeddingError:
            write = "EmbeddingError"

    with closing(sqlite3.connect(path)) as db:
        widths = db.execute("SELECT dims, length(vector) / 4 FROM memories").fetchall()

    async with MemoryStore(path, Model()) as reopened:
        try:
            answer = f"{len(await reopened.recall('A query'))} hits"
        except ValueError as error:
            answer = f"ValueError: {str(error).split('.')[0]}"

    print("Expected the malformed vector to be rejected before reaching SQLite.")
    print(f"Got write={write}, stored (declared width, float count)={widths}")
    print(f"A valid query after reopening: {answer}")
    return int(write == "add" and widths == [(2, 4)] and answer.startswith("ValueError"))


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
