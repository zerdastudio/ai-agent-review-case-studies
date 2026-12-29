"""A partial same-stamp migration leaves the smaller space unreachable."""
import asyncio
from contextlib import closing
import logging
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import QUERY, EmbedderChain, EmbeddingError, MemoryStore

logging.getLogger("vector_memory").disabled = True


class Model:
    model_id = "model@native"
    text_to_slot = {"first fact": 0, "second fact": 1, "third fact": 2}

    def __init__(self, dims, successful_documents=None):
        self.dims = dims
        self.successful_documents = successful_documents
        self.document_calls = 0

    async def embed(self, texts, kind):
        if kind != QUERY:
            self.document_calls += 1
            if self.successful_documents is not None and self.document_calls > self.successful_documents:
                raise ConnectionError("migration provider failed")
        return [[float(i == self.text_to_slot[text]) for i in range(self.dims)] for text in texts]


async def run(folder):
    path = str(folder / "memory.db")
    async with MemoryStore(path, Model(3)) as store:
        for text in Model.text_to_slot:
            await store.remember(text)
        try:
            # One request discovers the target size, one migrates the first row.
            await store.reembed(Model(4, successful_documents=2), batch=1)
        except EmbeddingError:
            pass
        else:
            raise AssertionError("migration did not stop")

        with closing(sqlite3.connect(path)) as check:
            widths = check.execute("SELECT text, dims FROM memories ORDER BY id").fetchall()
        store.chain = EmbedderChain([Model(4)])
        try:
            got = [hit.text for hit in await store.recall("first fact")]
        except EmbeddingError as error:
            got = f"EmbeddingError: {error}"

        print(f"Persisted active vectors: {widths}")
        print(f"Spaces reported by stats: {(await store.stats())['by_model']}")
        print("Expected recall in the 4-number space: ['first fact']")
        print(f"Got: {got}")
        return int(widths[0] == ("first fact", 4) and got != ["first fact"])


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        code = asyncio.run(run(folder))
    finally:
        shutil.rmtree(folder)
    sys.exit(code)
