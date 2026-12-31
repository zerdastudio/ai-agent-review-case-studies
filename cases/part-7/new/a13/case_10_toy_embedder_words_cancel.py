"""HashingEmbedder: two words in one bucket with opposite signs cancel, and the text has no vector at all."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore


async def main(folder):
    text = "The train is on Friday."
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for one in ("train", "Friday"):
            print(f"remember({one!r}):", (await s.remember(one)).op)
        print(f"expected: remember({text!r}) stores it, and it is close to the texts that share its words")
        try:
            d = await s.remember(text)
        except EmbeddingError as e:
            print(f"got:      EmbeddingError: {e}")
            print("memories in the store:", (await s.stats())["active"], "(the text is not one of them)")
            return True
        print("got:     ", d)
        return False

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
