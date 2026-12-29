import os, shutil, subprocess, sys, tempfile

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
STAND_IN = '''
class _Data:
    def __init__(self, i, v): self.index, self.embedding = i, v
class _Reply:
    def __init__(self, data): self.data = data
class _Embeddings:
    async def create(self, model, input, **kw):
        # "fact N ..." texts share a direction; texts of "other" pairs are at right angles
        return _Reply([_Data(i, [0.0, 1.0] if t.startswith("other") else [1.0, 0.0]) for i, t in enumerate(input)])
class AsyncOpenAI:
    def __init__(self, **kw): self.embeddings = _Embeddings()
'''


def main(folder):
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write(STAND_IN)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        rows = ", ".join(f'["fact {i} in some words of the user", "fact {i} in other words of the user"]' for i in range(200))
        f.write(f'paraphrases = [{rows}]\nunrelated = [["fact 1", "other 1"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.pathsep.join([SRC, folder]), PYTHONDONTWRITEBYTECODE="1",
               PYTHONUNBUFFERED="1")      # as in most containers and CI jobs; without it the code is 120
    command = [sys.executable, "-B", "-m", "vector_memory.calibrate", pairs]
    whole = subprocess.run(command, env=env, capture_output=True, text=True, cwd=folder)
    print("read to the end:", whole.stdout.splitlines()[-1] if whole.stdout else whole.stderr, "| exit code", whole.returncode)
    p = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=folder)
    p.stdout.close()                       # what `| head` does once it has its lines
    err = p.stderr.read()
    p.stderr.close()
    code = p.wait()
    print("the reader of the report stops early: expected exit code 0 (the model separates the pairs), got", code)
    print("last line of stderr:", err.strip().splitlines()[-1] if err.strip() else "-")
    return whole.returncode == 0 and code == 1


folder = tempfile.mkdtemp()
try:
    code = 1 if main(folder) else 0
finally:
    shutil.rmtree(folder)
sys.exit(code)
