import asyncio, atexit, logging, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.dont_write_bytecode = True
import unicodedata
from vector_memory import HashingEmbedder, MemoryStore
from vector_memory.rerank import OverlapReranker
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)


async def main():
    nfc = unicodedata.normalize("NFC", "café résumé Zoë")
    nfd = unicodedata.normalize("NFD", nfc)   # the same words, as macOS file names and some editors write them
    async with MemoryStore(os.path.join(tmp, "m.db"), HashingEmbedder()) as s:
        await s.remember(nfc)
        d = await s.remember(nfd)
    score = (await OverlapReranker().rerank(nfc, [nfd]))[0]
    print("expected: the same three words: distance near 0 (update), overlap score 1.0")
    print(f"got: {d.op}, distance {d.distance:.3f}, overlap score {score}")
    return int(d.op != "update" or score != 1.0)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
