"""A pairs file that cannot be read (nested too deeply) exits with 1, 'the model does not separate', not 2."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
from vector_memory import calibrate as _calibrate_fn


class Table:
    """A small embedder: text -> vector, from a table."""
    def __init__(self, table, model_id):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def case(folder):
    import subprocess
    path = os.path.join(folder, "pairs.toml")
    with open(path, "w") as f:
        f.write("paraphrases = " + "[" * 20000 + "]" * 20000 + "\n")
    src = sys.path[0]
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], cwd=folder, text=True,
                       capture_output=True, env={**os.environ, "PYTHONPATH": src, "OPENAI_API_KEY": "x"})
    print("expected exit code 2 (nothing measured, unusable pairs file), got", p.returncode)
    print("stderr ends with:", p.stderr.strip()[-120:])
    return p.returncode == 1


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(case(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
