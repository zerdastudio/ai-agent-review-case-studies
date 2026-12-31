import asyncio, logging, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
from vector_memory import *
import vector_memory

class Fixed:
    """A small offline embedder: a table from text to vector. An unknown text is a failed call."""
    def __init__(self, table, model_id="primary@2"):
        self.table, self.model_id = dict(table), model_id
    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]

def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]

def finish(main):
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)

# The SDK client refuses its configuration in the constructor: nothing is measured, and the exit code must not be 1.
import subprocess
def main(folder):
    # a stand-in for the openai package: like the real one, it parses base_url when the client is built
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write("import urllib.parse\nclass AsyncOpenAI:\n"
                "    def __init__(self, *, api_key=None, base_url=None, max_retries=2):\n"
                "        urllib.parse.urlsplit(base_url or '').port   # ValueError: not a port\n")
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    src = os.path.dirname(os.path.dirname(vector_memory.__file__))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([src, folder]), OPENAI_API_KEY="test")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url",
                        "http://localhost:80a/v1"], env=env, cwd=folder, capture_output=True, text=True)
    print("stdout:", repr(p.stdout), "| last line of stderr:", p.stderr.strip().splitlines()[-1])
    print("expected: exit code 2 (nothing measured because of the setup); got:", p.returncode)
    return p.returncode == 1 and "verdict" not in p.stdout
finish(main)
