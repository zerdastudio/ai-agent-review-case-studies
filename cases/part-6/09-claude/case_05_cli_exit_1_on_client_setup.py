"""A client that cannot even be built (a malformed --base-url) ends the command with 1, 'the model does not separate them'."""
import asyncio, logging, math, os, shutil, sys, tempfile, warnings
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import numpy as np
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, calibrate
logging.disable(logging.CRITICAL)
warnings.simplefilter("ignore")


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


import subprocess

# A stand-in for the SDK, which is not installed: like the real client, its constructor refuses a malformed URL with an
# error of its own that is neither ImportError nor RuntimeError.
SDK = """
class InvalidURL(Exception):
    pass


class AsyncOpenAI:
    def __init__(self, api_key=None, base_url=None, max_retries=2):
        if base_url and not base_url.rpartition(":")[2].strip("/").isdigit():
            raise InvalidURL(f"Invalid port: {base_url!r}")
"""


async def go(path):
    folder = os.path.dirname(path)
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write(SDK)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    src = os.path.abspath(sys.path[0])
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.pathsep.join([src, folder]))
    run = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url",
                          "http://localhost:80a/v1"], env=env, capture_output=True, text=True)
    print("expected: exit 2 (setup), or 3; nothing was measured")
    print("got: exit", run.returncode, "- report printed:", bool(run.stdout), "- last line:", run.stderr.strip().splitlines()[-1])
    return run.returncode == 1 and not run.stdout


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(folder, "m.db")))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
