import asyncio, logging, os, shutil, sqlite3, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np
from vector_memory import (Calibration, EmbedderChain, EmbeddingError, HashingEmbedder, MemoryStore, calibrate)
logging.getLogger("vector_memory").setLevel(logging.CRITICAL)


class Table:
    """A small embedder: a fixed vector for each text."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(db):
    path = db + ".toml"
    with open(path, "w") as f:
        f.write("paraphrases = " + "[" * 5000 + "]" * 5000 + "\n")     # not a list of pairs, not readable
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), FAKE_KEY="x", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path, "--key-env", "FAKE_KEY"],
                       env=env, capture_output=True, text=True, timeout=25)
    print("expected exit code 2 (nothing measured: an unreadable pairs file)")
    print("got exit code", p.returncode, "| last line:", p.stderr.strip().splitlines()[-1][:110])
    return p.returncode != 2


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(main(os.path.join(folder, "m.db")))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
