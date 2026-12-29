import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

import subprocess
tmp = tempfile.mkdtemp()
try:
    pairs = os.path.join(tmp, "pairs.toml")
    open(pairs, "w").write("paraphrases = " + "[" * 5000 + "]" * 5000 + '\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="k", PYTHONPATH=sys.path[0])
    r = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=env, capture_output=True, text=True)
finally: shutil.rmtree(tmp)
print("expected: exit code 2, a malformed pairs file")
print("got     : exit code", r.returncode, "|", [l[:150] for l in r.stderr.strip().splitlines()[-1:]])
sys.exit(1 if r.returncode == 1 else 0)
