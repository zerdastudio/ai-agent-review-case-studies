"""A pairs file that cannot be parsed ends with exit code 1, 'measured, does not separate'."""
import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder that answers from a table of vectors."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def go(path):
    pairs = path + ".toml"
    with open(pairs, "w") as f:
        f.write("paraphrases = " + "[" * 20000 + "]" * 20000 + "\n")     # valid TOML, nested too deep to be read
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), OPENAI_API_KEY="unused")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=env, capture_output=True, text=True)
    print("expected: exit code 2 (nothing measured: the pairs file cannot be used)")
    print(f"got:      exit code {p.returncode}, stderr ends with {p.stderr.strip().splitlines()[-1][:120]!r}")
    return p.returncode != 2


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
