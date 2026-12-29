"""A report whose reader goes away makes a good model exit with 1, the code for a model that does not separate the pairs."""
import asyncio, logging, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
import vector_memory as vm
from vector_memory import EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


FAKE = '''
class _E:
    async def create(self, model, input, **k):
        class D: pass
        out = []
        for i, t in enumerate(input):
            d = D(); d.index = i; d.embedding = [0.0, 1.0] if t.startswith("other") else [1.0, 0.0]; out.append(d)
        r = D(); r.data = out
        return r
class AsyncOpenAI:
    def __init__(self, **k): self.embeddings = _E()
'''


async def main(folder):
    with open(os.path.join(folder, "openai.py"), "w") as f:       # a stand-in for the SDK, offline
        f.write(FAKE)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write("paraphrases = [" + ",".join(f'["fact {i}", "same {i}"]' for i in range(6000)) + "]\n")
        f.write('unrelated = [["fact 0", "other 0"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="x", PYTHONPATH=os.pathsep.join([SRC, folder]), PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-B", "-m", "vector_memory.calibrate", pairs]
    whole = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=folder)
    print("read to the end:", whole.stdout.splitlines()[-1:], "exit", whole.returncode)
    r, w = os.pipe()
    os.close(r)                                                   # the reader (head, less) has gone
    cut = subprocess.run(cmd, env=env, stdout=w, stderr=subprocess.PIPE, text=True, cwd=folder)
    os.close(w)
    print("reader gone: expected any code but 1, since the model separates the pairs; got", cut.returncode,
          "|", cut.stderr.strip().splitlines()[-1:])
    return whole.returncode == 0 and cut.returncode == 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
