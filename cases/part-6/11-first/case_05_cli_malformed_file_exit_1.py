import asyncio, logging, os, shutil, sqlite3, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vector_memory
from vector_memory import *
logging.disable(logging.CRITICAL)
TMP = tempfile.mkdtemp()


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


# A malformed pairs file (thousands of open brackets) ends in a traceback with exit code 1, not 2.
import subprocess
path = os.path.join(TMP, "pairs.toml")
with open(path, "w") as f:
    f.write("paraphrases = " + "[" * 5000)
env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=sys.path[0], PYTHONDONTWRITEBYTECODE="1")
p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, capture_output=True, text=True)
print("expected: exit code 2 (nothing measured: a malformed pairs file)")
print("got     : exit code", p.returncode, "|", p.stderr.strip().splitlines()[-1][:150])
finish(p.returncode == 1)
