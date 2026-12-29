import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# The zero-width non-joiner inside a Persian word is neither a space nor punctuation, but it splits the word.
async def main():
    joined, split = "می\u200cخواهم", "می خواهم"
    async with MemoryStore(os.path.join(TMP, "m.db"), HashingEmbedder()) as s:
        await s.remember(joined)
        return (await s.recall("خواهم"))[0].distance, (await s.recall(joined))[0].distance

part, whole = asyncio.run(main())
print("expected: one word, so a query with only its second half is at distance 1 (as 'day' and 'someday')")
print(f"got     : {part:.3f} (the whole word: {whole:.3f})")
finish(part < 0.9)
