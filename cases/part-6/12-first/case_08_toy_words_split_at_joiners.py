"""The toy tokenizer cuts a word at an invisible joiner, which is neither a space nor punctuation."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(folder):
    sri = "\u0dc1\u0dca\u200d\u0dbb\u0dd3"            # Sinhala "sri": one word, written with a zero-width joiner
    part = "\u0dbb\u0dd3"                              # what follows the joiner, as a word of its own
    whole = sri.replace("\u200d", "")
    [score] = await vm.OverlapReranker().rerank(sri, [part])
    [plain] = await vm.OverlapReranker().rerank(whole, [part])
    print(f"share of the query's words in a text that has none of them: expected 0.0 (as without the joiner: {plain})")
    print("got:", score)
    a, b = await vm.HashingEmbedder(256).embed([sri, part], "document")
    print(f"HashingEmbedder: cosine distance between two different words: {1 - sum(x * y for x, y in zip(a, b)):.3f}")
    return plain == 0.0 and score > 0


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
