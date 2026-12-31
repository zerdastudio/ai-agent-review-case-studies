import asyncio, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
import vector_memory as vm


class Table:
    """A small offline embedder: answers from a table, fails on a text it does not know."""
    def __init__(self, table, model_id):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


class During:
    """A reranker that lets something else happen while it works."""
    def __init__(self, what=None):
        self.what, self.seen = what, None

    async def rerank(self, query, documents):
        self.seen = len(documents)
        if self.what:
            await self.what()
        return [1.0] * len(documents)


async def main(folder):
    path = os.path.join(folder, "pairs.toml")
    with open(path, "w") as f:       # a pairs file nested too deep to be read
        f.write("paraphrases = " + "[" * 20000 + "]" * 20000 + "\n")
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), OPENAI_API_KEY="offline")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=folder,
                       capture_output=True, text=True)
    print("expected: exit code 2 (nothing measured: the pairs file cannot be used)")
    print("got:      exit code", p.returncode, "|", (p.stderr.strip().splitlines() or [""])[-1][:150])
    return p.returncode != 2


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
