"""A client that cannot be built (bad --base-url) exits with 1, the code for 'does not separate'."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import logging; logging.disable(logging.CRITICAL)
import math
import numpy as np
from vector_memory import *


class Table:
    """A small offline embedder: text -> vector."""
    def __init__(self, table, model_id): self.table, self.model_id = table, model_id
    async def embed(self, texts, kind): return [list(self.table[t]) for t in texts]


def at(d):   # a unit vector at cosine distance d from [1, 0]
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


import subprocess
d = tempfile.mkdtemp()
try:
    # the openai SDK is not installed here: a stand-in that refuses a malformed URL in its constructor, as the SDK does
    with open(os.path.join(d, "openai.py"), "w") as f:
        f.write("class InvalidURL(Exception): pass\n"
                "class AsyncOpenAI:\n"
                "    def __init__(self, **kw): raise InvalidURL(\"Invalid port: 'port'\")\n")
    with open(os.path.join(d, "pairs.toml"), "w") as f:
        f.write('paraphrases = [["a b", "a c"]]\nunrelated = [["a b", "x y"]]\n')
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", os.path.join(d, "pairs.toml"),
                        "--base-url", "http://localhost:port/v1"], capture_output=True, text=True, cwd=d,
                       env={**os.environ, "OPENAI_API_KEY": "x", "PYTHONPATH": os.pathsep.join([sys.path[0], d])})
finally:
    shutil.rmtree(d)
print("expected: exit 2 (setup) or 3 (calls failed): nothing was measured")
print("got:      exit", p.returncode, "|", p.stderr.strip().splitlines()[-1], "| stdout:", repr(p.stdout))
sys.exit(1 if p.returncode == 1 and "InvalidURL" in p.stderr else 0)
