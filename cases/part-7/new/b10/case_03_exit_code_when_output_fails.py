"""The command exits with 1 ("does not separate") for a model that separates, when the report cannot be written."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CHILD = '''
import sys, types
sys.path.insert(0, sys.argv.pop(1))
from types import SimpleNamespace as N
TABLE = {"a": [1, 0, 0], "a2": [1, .3, 0], "b": [0, 1, 0], "c": [0, 0, 1]}
class Client:                      # stands in for the provider's SDK: no network
    def __init__(self, **kw): self.embeddings = self
    async def create(self, model, input, **kw):
        return N(model=model, data=[N(index=i, embedding=[float(x) for x in TABLE[t]]) for i, t in enumerate(input)])
sys.modules["openai"] = types.SimpleNamespace(AsyncOpenAI=Client)
from vector_memory.calibrate import main
raise SystemExit(main(sys.argv[1:]))
'''
folder = tempfile.mkdtemp()
try:
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "a2"]]\nunrelated = [["b", "c"]]\n')
    env = {**os.environ, "OPENAI_API_KEY": "x", "PYTHONUNBUFFERED": "1"}   # as in most containers
    cmd = [sys.executable, "-B", "-c", CHILD, SRC, pairs]
    fine = subprocess.run(cmd, env=env, capture_output=True, text=True)
    with open("/dev/full", "w") as full:   # a disk with no space left
        other = subprocess.run(cmd, env=env, stdout=full, stderr=subprocess.PIPE, text=True)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("report on a working output:", fine.stdout.strip().splitlines()[-1:], "exit", fine.returncode)
print("expected: not 1, which means 'measured: the model does not separate them'")
print("got:      exit", other.returncode, "|", other.stderr.strip().splitlines()[-1:])
sys.exit(1 if fine.returncode == 0 and other.returncode == 1 else 0)
