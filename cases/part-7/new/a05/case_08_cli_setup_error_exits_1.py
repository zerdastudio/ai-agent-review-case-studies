"""The command line exits with 1 (measured: not separated) when the client cannot be built from --base-url."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate

class Table:
    """A small embedder that answers from a table; with an empty table it is down."""
    def __init__(self, table, model_id):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(distance):
    """A unit vector at this cosine distance from [1, 0]."""
    c = 1.0 - distance
    return [c, (1.0 - c * c) ** 0.5]

import subprocess
# A stand-in for the openai SDK, which is not installed here: like the real one, its constructor parses base_url
# and raises on a port that is not a number.
RUN = '''
import runpy, sys, types
from urllib.parse import urlsplit
sys.path.insert(0, sys.argv.pop(1))
class AsyncOpenAI:
    def __init__(self, *, api_key, base_url, max_retries):
        urlsplit(base_url).port
sys.modules["openai"] = types.SimpleNamespace(AsyncOpenAI=AsyncOpenAI)
runpy.run_module("vector_memory.calibrate", run_name="__main__")
'''
async def main(path):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = subprocess.run([sys.executable, "-B", "-c", RUN, os.path.join(root, "src"),
                        os.path.join(root, "examples", "pairs.toml"), "--base-url", "http://localhost:port/v1"],
                       capture_output=True, text=True, env=dict(os.environ, OPENAI_API_KEY="none"))
    print("stderr ends with:", p.stderr.strip().splitlines()[-1])
    print("stdout:", repr(p.stdout), "(nothing was measured)")
    print("expected: exit code 2 (nothing measured because of the setup)")
    print("got:      exit code", p.returncode)
    return p.returncode == 1 and "Port could not be cast" in p.stderr

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(os.path.join(folder, "memory.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
