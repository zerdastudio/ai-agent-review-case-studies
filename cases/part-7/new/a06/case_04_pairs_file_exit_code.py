import asyncio, atexit, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.dont_write_bytecode = True
from vector_memory import EmbedderChain, MemoryStore, calibrate
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)
tmp = tempfile.mkdtemp()
atexit.register(shutil.rmtree, tmp, True)
DB = os.path.join(tmp, "m.db")


class Table:
    """A small offline embedder: fixed vectors by text."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, (1 - (1 - d) ** 2) ** 0.5]


async def main():
    path = os.path.join(tmp, "pairs.toml")
    with open(path, "w") as f:               # an unreadable pairs file: brackets that never close
        f.write("paraphrases = " + "[" * 20000)
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), OPENAI_API_KEY="unused")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=tmp,
                       capture_output=True, text=True)
    print("expected: exit code 2 (nothing measured because of the pairs file)")
    print("got: exit code", p.returncode, "|", p.stderr.strip().splitlines()[-1][:150])
    return int(p.returncode != 2)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
