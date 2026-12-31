"""The command measures, the model separates, but the report cannot be written (full disk): an undocumented exit code."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
CHILD = r'''
import sys, types
sys.path.insert(0, sys.argv.pop(1))
class Item:
    def __init__(s, i, e): s.index, s.embedding = i, e
T = {"a": [1., 0.], "b": [.9, .43588989], "c": [0., 1.]}
class Client:                      # stands in for the SDK, not for the library
    def __init__(s, **kw): s.embeddings = s
    async def create(s, model, input, **kw):
        return types.SimpleNamespace(model=model, data=[Item(i, T[t]) for i, t in enumerate(input)])
sys.modules["openai"] = types.SimpleNamespace(AsyncOpenAI=Client)
from vector_memory.calibrate import main
raise SystemExit(main(sys.argv[1:]))
'''
d = tempfile.mkdtemp()
try:
    pairs = os.path.join(d, "p.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = {**os.environ, "OPENAI_API_KEY": "x"}
    def go(out):
        return subprocess.run([sys.executable, "-B", "-c", CHILD, SRC, pairs], env=env, stdout=out,
                              stderr=subprocess.PIPE, text=True, cwd=d)
    good = go(subprocess.PIPE)
    with open("/dev/full", "w") as full:
        bad = go(full)
finally:
    shutil.rmtree(d)
print("normal output:", good.returncode, "|", good.stdout.strip().splitlines()[-1])
print("expected on a full output: one of the documented codes, 0 to 3")
print("got:", bad.returncode, "|", (bad.stderr.strip().splitlines() or ["-"])[-1])
sys.exit(1 if good.returncode == 0 and bad.returncode not in (0, 1, 2, 3) else 0)
