"""The API table gives remember(text, confidence=0.5) and recall(query, k=5, min_confidence=0.0, ...): called like that they raise TypeError."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import vector_memory as vm
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


async def main(folder):
    bad = False
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(64)) as s:
        for name, call in (("remember(text, 0.9)", lambda: s.remember("The client pays in 30 days", 0.9)),
                           ("recall(query, 5, 0.0)", lambda: s.recall("client pays", 5, 0.0))):
            try:
                print(name, "expected: an answer; got:", await call())
            except TypeError as e:
                print(name, "expected: an answer; got: TypeError:", e)
                bad = True
    return bad


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
