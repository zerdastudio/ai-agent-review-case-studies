"""A report that cannot be written (the reader of the pipe has gone) turns a good model into exit code 1."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.disable(logging.CRITICAL)

def cli(tmp, pairs_text, stdout):
    """The real command line, on a stand-in for the openai SDK (not installed): it answers from a table."""
    with open(os.path.join(tmp, "openai.py"), "w") as f:
        f.write("from types import SimpleNamespace as N\n"
                "T = {'a': [1.0, 0.0], 'b': [1.0, 0.1], 'c': [0.0, 1.0]}\n"
                "class AsyncOpenAI:\n"
                "    def __init__(self, **k): self.embeddings = self\n"
                "    async def create(self, model, input, **k):\n"
                "        return N(data=[N(index=i, embedding=T[t]) for i, t in enumerate(input)])\n")
    pairs = os.path.join(tmp, "pairs.toml")
    with open(pairs, "w") as f: f.write(pairs_text)
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], stdout=stdout,
                       stderr=subprocess.PIPE, text=True, cwd=tmp,
                       env={**os.environ, "PYTHONPATH": SRC + os.pathsep + tmp, "OPENAI_API_KEY": "k",
                            "PYTHONUNBUFFERED": "1"})
    return p.returncode, (p.stderr.strip().splitlines() or [""])[-1]
GOOD = 'paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n'

async def main(tmp):
    good = cli(tmp, GOOD, subprocess.PIPE)[0]
    print("control, the output is read: exit code", good)
    r, w = os.pipe(); os.close(r)                          # as in `... | head -1`, once head has ended
    try: code, err = cli(tmp, GOOD, w)
    finally: os.close(w)
    print("stderr, last line:", err)
    print("expected: not 1: the model separates these pairs")
    print("got     : exit code", code)
    return good == 0 and code == 1

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(main(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
