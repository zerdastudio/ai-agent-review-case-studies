import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm
from vector_memory import EmbedderChain, MemoryStore

TMP = tempfile.mkdtemp()


class Table:
    """An embedder that answers from a table; `down` turns it off."""
    def __init__(self, table, model_id="main@2"):
        self.table, self.model_id, self.down = table, model_id, False

    async def embed(self, texts, kind):
        if self.down:
            raise RuntimeError("provider down")
        return [self.table[t] for t in texts]


def finish(bad):
    shutil.rmtree(TMP, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


import subprocess
# a stand-in for the openai SDK, whose client (like the real one) refuses a malformed base_url when it is built
with open(os.path.join(TMP, "openai.py"), "w") as f:
    f.write("class InvalidURL(Exception): pass\n"
            "class AsyncOpenAI:\n"
            "    def __init__(self, *, base_url=None, **k):\n"
            "        if base_url and '[' in base_url: raise InvalidURL('Invalid port: ' + base_url)\n")
pairs = os.path.join(TMP, "pairs.toml")
with open(pairs, "w") as f:
    f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
env = dict(os.environ, OPENAI_API_KEY="k", PYTHONPATH=os.pathsep.join([TMP, sys.path[0]]), PYTHONDONTWRITEBYTECODE="1")
p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url", "http://[bad"],
                   env=env, capture_output=True, text=True, cwd=TMP)
print("expected: exit 2 (nothing was measured because of the setup), or 3; never 1, 'the model does not separate'")
print("got:      exit", p.returncode, "| stdout:", repr(p.stdout), "| stderr ends:", p.stderr.strip().splitlines()[-1:])
finish(p.returncode == 1 and "InvalidURL" in p.stderr)
