"""Unbuffered output on a full disk: the model separates the pairs, and the command exits 1, "it does not"."""
import asyncio, os, shutil, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
import subprocess

FAKE = '''
import math, types
class AsyncOpenAI:
    """A stand-in for the provider's SDK: duplicates at 0, paraphrases at 0.1, unrelated at 1."""
    def __init__(self, **kw):
        self.embeddings = self
    async def create(self, *, model, input):
        table = {"a": [1.0, 0.0], "a2": [1.0, 0.0], "b": [0.9, math.sqrt(1 - 0.81)], "c": [0.0, 1.0]}
        return types.SimpleNamespace(model=model, data=[types.SimpleNamespace(index=i, embedding=table[t])
                                                        for i, t in enumerate(input)])
'''
if not os.path.exists("/dev/full"):
    print("no /dev/full here: nothing measured")
    sys.exit(0)
folder = tempfile.mkdtemp()
try:
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write(FAKE)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('duplicates = [["a", "a2"]]\nparaphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = {**os.environ, "PYTHONPATH": os.path.abspath(SRC) + os.pathsep + folder, "OPENAI_API_KEY": "x",
           "PYTHONUNBUFFERED": "1"}                # as in most containers
    cmd = [sys.executable, "-B", "-m", "vector_memory.calibrate", pairs]
    ok = subprocess.run(cmd, env=env, capture_output=True, text=True)
    with open("/dev/full", "w") as full:
        bad = subprocess.run(cmd, env=env, stdout=full, stderr=subprocess.PIPE, text=True)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("with a working output: exit", ok.returncode, "|", ok.stdout.strip().splitlines()[-1:])
print("expected with a full disk: any code but 1 (1 = measured, and the model does not separate the pairs)")
print("got: exit", bad.returncode, "|", bad.stderr.strip().splitlines()[-1:])
sys.exit(1 if ok.returncode == 0 and bad.returncode == 1 else 0)
