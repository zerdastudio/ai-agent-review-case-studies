"""HashingEmbedder: words that share nothing fall in one bucket: distance 0, or a zero vector that is refused."""
import asyncio
import logging
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore  # noqa: E402

logging.disable(logging.CRITICAL)


async def run(folder, name, *texts):
    out = []
    async with MemoryStore(f"{folder}/{name}.db", HashingEmbedder()) as s:   # default size and thresholds
        for t in texts:
            try:
                d = await s.remember(t)
                out.append((t, d.op, d.distance, d.text))
            except EmbeddingError as e:
                out.append((t, "EmbeddingError", str(e)))
        return out, (await s.stats())["active"]


async def main():
    folder = tempfile.mkdtemp()
    try:
        control, n0 = await run(folder, "control", "car", "banana")
        same, n1 = await run(folder, "same", "meeting", "flight")
        cancel, n2 = await run(folder, "cancel", "Friday", "train", "Friday train")
    finally:
        shutil.rmtree(folder)
    print("expected: texts that share no word are far apart (add, add), and a text with words has a vector")
    print(f"got, control: {control}, active {n0}")
    print(f"got, two words in one bucket, same sign: {same}, active {n1}")
    print(f"got, two words in one bucket, opposite signs: {cancel}, active {n2}")
    return int(n0 == 2 and (n1 != 2 or cancel[2][1] == "EmbeddingError"))


sys.exit(asyncio.run(main()))
