import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
# A stand-in for the openai SDK, whose vectors separate the pairs perfectly: "a..." and "b..." texts are orthogonal.
SDK = '''
from types import SimpleNamespace as R
class AsyncOpenAI:
    def __init__(self, **kw): self.embeddings = self
    async def create(self, model, input, **kw):
        return R(data=[R(index=i, embedding=[1.0, 0.1 * (t[1] == "2"), 0.0] if t[0] == "a" else [0.0, 0.0, 1.0])
                       for i, t in enumerate(input)])
'''
def run(tmp, reader, unbuffered=""):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([SRC, tmp]), OPENAI_API_KEY="x", PYTHONDONTWRITEBYTECODE="1",
               PYTHONUNBUFFERED=unbuffered)
    p = subprocess.Popen([sys.executable, "-B", "-m", "vector_memory.calibrate", os.path.join(tmp, "pairs.toml")],
                         env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if not reader:
        p.stdout.close()      # what `| head`, `| grep -q` or a pager do when they have seen enough
        err = p.stderr.read(); p.stderr.close(); p.wait()
        return p.returncode, "", err.decode()
    out, err = p.communicate()
    return p.returncode, out.decode(), err.decode()

tmp = tempfile.mkdtemp()
try:
    open(os.path.join(tmp, "openai.py"), "w").write(SDK)
    with open(os.path.join(tmp, "pairs.toml"), "w") as f:
        f.write("paraphrases = [%s]\n" % ",".join(f'["a1 fact number {i}", "a2 fact number {i}"]' for i in range(20)))
        f.write('unrelated = [["a1 fact", "b1 other"]]\n')
    code, out, err = run(tmp, True)
    print("output read to the end :", "exit code", code, "|", out.splitlines()[-1:] or err[-300:])
    assert code == 0, "the pairs must separate for this case to mean something"
    print("expected: 0 again, the same model, pairs and distances, when nobody reads the output")
    codes = []
    for mode, flag in (("PYTHONUNBUFFERED=1", "1"), ("default buffering", "")):
        code, _, err = run(tmp, False, flag)
        codes.append(code)
        print(f"got     : exit code {code} with {mode} |", err.strip().splitlines()[-1:])
finally:
    shutil.rmtree(tmp)
sys.exit(1 if codes[0] == 1 else 0)
