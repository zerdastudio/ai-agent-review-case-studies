"""Reopening an existing store after chdir resolves its database path again."""

import asyncio
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vector_memory import HashingEmbedder, MemoryStore


async def run(root):
    original = root / "original"
    other = root / "other"
    original.mkdir()
    other.mkdir()
    os.chdir(original)
    store = MemoryStore("memory.db", HashingEmbedder())
    async with store:
        saved = await store.remember("The original project's invoice terms.")

    os.chdir(other)
    async with store:
        try:
            reopened = (await store.get(saved.memory_id))["text"]
        except KeyError:
            reopened = "<missing>"
        active = (await store.stats())["active"]
        second_file = (other / "memory.db").exists()

    async with MemoryStore(str(original / "memory.db"), HashingEmbedder()) as original_store:
        original_text = (await original_store.get(saved.memory_id))["text"]

    print(f"Expected reopening to read {original_text!r}, active=1, second database=False")
    print(f"Got reopening text={reopened!r}, active={active}, second database={second_file}")
    return reopened != original_text or active != 1 or second_file


if __name__ == "__main__":
    previous = Path.cwd()
    folder = Path(tempfile.mkdtemp())
    try:
        failed = asyncio.run(run(folder))
    finally:
        os.chdir(previous)
        shutil.rmtree(folder)
    sys.exit(int(failed))
