import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table, and fails for a text it does not know."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import subprocess
# a stand-in for the openai SDK: "a", "b" are close, "c" is far, so the model separates the pairs
with open(os.path.join(TMP, "openai.py"), "w") as f:
    f.write("""
from types import SimpleNamespace as NS
class AsyncOpenAI:
    def __init__(self, **k): self.embeddings = self
    async def create(self, model, input, **k):
        return NS(data=[NS(index=i, embedding=[0.0, 1.0] if t.startswith("c") else [1.0, 0.1 * t.startswith("b")])
                        for i, t in enumerate(input)])
""")
ENV = dict(os.environ, OPENAI_API_KEY="k", PYTHONPATH=os.pathsep.join([TMP, sys.path[0]]), PYTHONDONTWRITEBYTECODE="1")
pairs = os.path.join(TMP, "pairs.toml")


def cli(**kw):
    return subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=ENV, cwd=TMP,
                          stderr=subprocess.PIPE, text=True, **kw)


with open(pairs, "w") as f:
    f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
good = cli(stdout=subprocess.DEVNULL).returncode
r, w = os.pipe()
os.close(r)                                  # the reader (head, less, a CI log) has gone away
short = cli(stdout=w)
with open(pairs, "w") as f:                  # a longer report does not fit in the output buffer
    f.write('paraphrases = [["a", "b"]]\nunrelated = [' + ", ".join(f'["a", "c{i}"]' for i in range(2000)) + "]\n")
good_long = cli(stdout=subprocess.DEVNULL).returncode
long = cli(stdout=w)
os.close(w)
print("exit codes when the output is read:", good, good_long)
print("expected: 0 for the same model and pairs when the reader of the output has gone (README lists only 0, 1, 2, 3)")
print("got:     ", short.returncode, "(short report),", long.returncode, "(long report);", long.stderr.strip().splitlines()[-1:])
finish(good == good_long == 0 and (short.returncode != 0 or long.returncode != 0))
