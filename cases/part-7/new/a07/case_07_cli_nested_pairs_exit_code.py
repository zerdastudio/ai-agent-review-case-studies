import asyncio, os, shutil, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "m.db")


class Table:
    """A small embedder: the vectors it is told to give, by text."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


import subprocess


async def go():
    path = os.path.join(tmp, "pairs.toml")
    with open(path, "w") as f:
        f.write("paraphrases = " + "[" * 100000 + "]" * 100000 + "\n")
    env = dict(os.environ, PYTHONPATH=sys.path[0], OPENAI_API_KEY="not-used")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, capture_output=True,
                       text=True)
    print("expected: exit code 2 (a pairs file that cannot be used, nothing measured)")
    print("got: exit code", p.returncode, "-", p.stderr.strip().splitlines()[-1][:120])
    return p.returncode == 1


try:
    bad = asyncio.run(go())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
