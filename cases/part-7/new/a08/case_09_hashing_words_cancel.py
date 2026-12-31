import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)


async def go(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        for control in ("Friday", "The train"):
            print("control:", repr(control), (await s.remember(control)).op)
        try:
            got = (await s.remember("The Friday train")).op
        except EmbeddingError as e:
            got = f"EmbeddingError: {e}"
        try:
            hits = [h.text for h in await s.recall("Friday train")]
        except EmbeddingError as e:
            hits = "EmbeddingError"
    print("expected: 'The Friday train' is stored, and recall('Friday train') finds the memories with its words")
    print(f"got:      remember: {got}; recall: {hits}")
    return got.startswith("EmbeddingError") or isinstance(hits, str)

if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
