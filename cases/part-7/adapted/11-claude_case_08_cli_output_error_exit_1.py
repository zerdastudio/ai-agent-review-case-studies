"""The reader of the report goes away (`| head -1`) with unbuffered output: a model that separates exits with 1."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
TMP = tempfile.mkdtemp()
SDK = '''
from types import SimpleNamespace as N
T = {"a": [1.0, 0.0], "b": [0.95, 0.1], "c": [1.0, 0.0], "d": [0.0, 1.0]}
class Embeddings:
    async def create(self, model, input, **extra):
        return N(data=[N(index=i, embedding=T[t]) for i, t in enumerate(input)])
class AsyncOpenAI:
    def __init__(self, **kw):
        self.embeddings = Embeddings()
'''
try:
    with open(os.path.join(TMP, "openai.py"), "w") as f:       # a stand-in for the provider
        f.write(SDK)
    pairs = os.path.join(TMP, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([SRC, TMP]), OPENAI_API_KEY="x", PYTHONUNBUFFERED="1")
    command = [sys.executable, "-B", "-m", "vector_memory.calibrate", pairs]
    whole = subprocess.run(command, env=env, cwd=TMP, capture_output=True, text=True, timeout=12)
    read, write = os.pipe()
    os.close(read)                                             # nobody reads the report
    cut = subprocess.run(command, env=env, cwd=TMP, stdout=write, stderr=subprocess.PIPE, text=True, timeout=12)
    os.close(write)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("report read whole:", whole.stdout.strip().splitlines()[-1], "| exit", whole.returncode)
print("expected: not 1, the code for a model that does not separate")
print("got     : exit", cut.returncode, "|", cut.stderr.strip().splitlines()[-1:])
bad = whole.returncode == 0 and cut.returncode == 1
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
