import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


def main(tmp):
    import unicodedata
    word = "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645"      # one Persian word, with its zero-width non-joiner
    part = "\u062e\u0648\u0627\u0647\u0645"                        # its second half, another word
    c = "\u200c"
    print("the character inside the word: category", unicodedata.category(c), "- a space:", c.isspace(),
          "- punctuation:", unicodedata.category(c).startswith("P"))
    score = asyncio.run(vm.OverlapReranker().rerank(word, [part]))[0]
    a, b = asyncio.run(vm.HashingEmbedder(256).embed([word, part], "document"))
    print("two different words: expected overlap 0.0, got", score)
    print("cosine of their vectors: expected 0, got", round(sum(x * y for x, y in zip(a, b)), 3))
    return score > 0


finish(main)
