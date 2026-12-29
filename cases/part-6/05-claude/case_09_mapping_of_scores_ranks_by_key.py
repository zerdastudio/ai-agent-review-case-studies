import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import HashingEmbedder, MemoryStore


class ByIndex:
    """Gives its scores as {index of the document: score}."""
    async def rerank(self, query, documents):
        self.reply = {i: (0.9 if "invoices" in d else 0.1) for i, d in enumerate(documents)}
        return self.reply


async def main(folder):
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder(256)) as s:
        for t in ("invoices paid monthly", "deploys frozen friday", "staging reset monday"):
            await s.remember(t)
        r = ByIndex()
        try:
            [hit] = await s.recall("invoices paid", k=1, reranker=r)
        except (ValueError, TypeError) as e:
            print("refused:", repr(e))
            return False
    print("the reranker's reply:", r.reply)
    print("expected: an error, or the invoices with score 0.9")
    print(f"got: {hit.text!r} with score {hit.score} (a key of the reply, not a score)")
    return hit.score not in r.reply.values()

    return bad

folder = tempfile.mkdtemp()
try:
    code = 1 if asyncio.run(main(folder)) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
