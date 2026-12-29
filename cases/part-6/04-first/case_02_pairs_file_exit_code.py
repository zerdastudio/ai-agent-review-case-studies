import asyncio, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
SRC = str(Path(__file__).resolve().parents[1] / "src")
sys.path.insert(0, SRC)
import logging; logging.getLogger("vector_memory").addHandler(logging.NullHandler())
from vector_memory import *


class Fixed:
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def line(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(tmp, bad):
    shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "OK")
    raise SystemExit(1 if bad else 0)


tmp = tempfile.mkdtemp()

# A malformed pairs file, nested too deeply for tomllib: nothing is measured, so the exit code has to be 2.
path = f"{tmp}/pairs.toml"
n = 100000
Path(path).write_text('paraphrases = ' + "[" * n + "]" * n + '\nunrelated = [["a", "b"]]\n')
env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=SRC, PYTHONDONTWRITEBYTECODE="1")
p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=tmp,
                   capture_output=True, text=True)
print("expected: exit 2 and 'cannot use ...' (setup: malformed pairs file)")
print("got: exit", p.returncode, "| last line of stderr:", p.stderr.strip().splitlines()[-1][:150])
finish(tmp, p.returncode == 1 and "cannot use" not in p.stderr)
