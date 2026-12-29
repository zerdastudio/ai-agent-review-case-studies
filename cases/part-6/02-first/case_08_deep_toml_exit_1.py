"""A malformed pairs file (nested too deep) exits with 1 and a traceback instead of 2."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: text -> vector, from a table. A text it does not have is a provider error."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """The unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


import subprocess


async def main(folder):
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write("paraphrases = " + "[" * 5000 + "\n")
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=sys.path[0])
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=env, capture_output=True,
                       text=True, timeout=20)
    print("expected exit code 2 (a pairs file that cannot be used), got", p.returncode)
    print("last line of stderr:", p.stderr.strip().splitlines()[-1][:150])
    return p.returncode == 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "no defect")
    sys.exit(1 if bad else 0)
