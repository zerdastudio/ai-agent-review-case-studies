import asyncio, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import numpy as np
from vector_memory import EmbedderChain, MemoryStore
from vector_memory.calibrate import calibrate


class Table:
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def finish(folder, expected, got, defect):
    shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    raise SystemExit(1 if defect else 0)


# The command line measures a model that separates, and the report goes to a full disk (/dev/full).
if not os.path.exists("/dev/full"):
    print("no /dev/full here: nothing to show")
    raise SystemExit(0)
folder = tempfile.mkdtemp()
CHILD = '''
import sys, types
sys.path.insert(0, sys.argv[1])
class Client:                       # stands in for the provider's SDK
    def __init__(self, **kw): self.embeddings = self
    async def create(self, model, input, **kw):
        t = {"p a": [1.0, 0.0], "p b": [0.8, 0.6], "u a": [1.0, 0.0], "u b": [0.0, 1.0]}
        return types.SimpleNamespace(model=model, data=[
            types.SimpleNamespace(index=i, embedding=t[x]) for i, x in enumerate(input)])
sdk = types.ModuleType("openai"); sdk.AsyncOpenAI = Client; sys.modules["openai"] = sdk
from vector_memory.calibrate import main
raise SystemExit(main(sys.argv[2:]))
'''
script, pairs = os.path.join(folder, "child.py"), os.path.join(folder, "pairs.toml")
with open(script, "w") as f:
    f.write(CHILD)
with open(pairs, "w") as f:
    f.write('paraphrases = [["p a", "p b"]]\nunrelated = [["u a", "u b"]]\n')


def code(out):
    with open(out, "w") as f:
        p = subprocess.run([sys.executable, "-B", script, sys.path[0], pairs], stdout=f, stderr=subprocess.PIPE,
                           text=True, env={**os.environ, "OPENAI_API_KEY": "none"})
    lines = [x for x in p.stderr.splitlines() if "Error" in x]
    return p.returncode, lines[:1]

good, full = code(os.path.join(folder, "report.txt")), code("/dev/full")
finish(folder, f"exit {good[0]}, as with a file that can be written: the distances are the same",
       f"exit {full[0]} {full[1]}", good[0] == 0 and full[0] != 0)
