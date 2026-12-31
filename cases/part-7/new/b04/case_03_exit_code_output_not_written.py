"""The command exits with 1, "the model does not separate them", when only the writing of the report failed."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)
if not os.path.exists("/dev/full"):
    print("no /dev/full here: nothing to check")
    sys.exit(0)
SDK = '''from types import SimpleNamespace as N
T = {"a": [1.0, 0.0], "b": [0.98, 0.2], "c": [0.0, 1.0]}
class Emb:
    async def create(self, model, input, **kw):
        return N(data=[N(index=i, embedding=T[t]) for i, t in enumerate(input)])
class AsyncOpenAI:
    def __init__(self, **kw):
        self.embeddings = Emb()
'''
tmp = tempfile.mkdtemp()
try:
    with open(os.path.join(tmp, "openai.py"), "w") as f:      # a stand-in for the provider's SDK
        f.write(SDK)
    with open(os.path.join(tmp, "p.toml"), "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONPATH=os.pathsep.join([SRC, tmp]), OPENAI_API_KEY="x")
    cmd = [sys.executable, "-B", "-m", "vector_memory.calibrate", os.path.join(tmp, "p.toml")]
    good = subprocess.run(cmd, env=env, cwd=tmp, capture_output=True, text=True)
    with open("/dev/full", "w") as full:
        done = subprocess.run(cmd, env=env, cwd=tmp, stdout=full, stderr=subprocess.PIPE, text=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"the same pairs, output read: exit {good.returncode}, {good.stdout.strip().splitlines()[-1:]}")
print("expected with the output on a full disk: not 1, which means that the model does not separate the pairs")
print(f"got: exit {done.returncode}, {done.stderr.strip().splitlines()[-1:]}")
sys.exit(1 if good.returncode == 0 and done.returncode == 1 else 0)
