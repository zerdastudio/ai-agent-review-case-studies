"""The report cannot be written (disk full): the command exits with 1, 'the model does not separate', though it does."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
OPENAI = '''
from types import SimpleNamespace as N
V = {"a": [1, 0], "b": [0.9, 0.43589], "c": [1, 0], "d": [0, 1]}
class AsyncOpenAI:
    def __init__(self, **k):
        self.embeddings = self
    async def create(self, *, model, input, **k):
        return N(model=model, data=[N(index=i, embedding=[float(x) for x in V[t]]) for i, t in enumerate(input)])
'''
if not os.path.exists("/dev/full"):
    print("no /dev/full here: nothing measured")
    sys.exit(0)
folder = tempfile.mkdtemp()
try:
    os.mkdir(os.path.join(folder, "sdk"))
    with open(os.path.join(folder, "sdk", "openai.py"), "w") as f:     # stands in for the provider's SDK
        f.write(OPENAI)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    env = {**os.environ, "PYTHONPATH": SRC + os.pathsep + os.path.join(folder, "sdk"), "OPENAI_API_KEY": "x",
           "PYTHONUNBUFFERED": "1"}      # as container images usually set it
    cmd = [sys.executable, "-B", "-m", "vector_memory.calibrate", pairs]
    good = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=folder)
    print(good.stdout.strip().splitlines()[-1:], "exit code", good.returncode)
    with open("/dev/full", "w") as full:
        r = subprocess.run(cmd, env=env, stdout=full, stderr=subprocess.PIPE, text=True, cwd=folder)
    print("same pairs, same model, output on a full disk")
    print("expected: any exit code but 1 (1 says that the model does not separate the pairs)")
    print("got: exit code", r.returncode, "-", (r.stderr.strip().splitlines() or [""])[-1])
finally:
    shutil.rmtree(folder)
sys.exit(1 if good.returncode == 0 and r.returncode == 1 else 0)
