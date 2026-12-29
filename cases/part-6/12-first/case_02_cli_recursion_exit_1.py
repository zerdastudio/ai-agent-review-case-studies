"""A malformed (deeply nested) pairs file ends the CLI with 1, 'the model does not separate them', instead of 2."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def main(folder):
    import subprocess
    path = os.path.join(folder, "pairs.toml")
    with open(path, "w") as f:
        f.write("paraphrases = " + "[" * 3000 + "]" * 3000 + '\nunrelated = [["a", "b"]]\n')
    src = sys.path[0]
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path, "--key-env", "CASE_KEY"],
                       env=dict(os.environ, PYTHONPATH=src, CASE_KEY="x"), capture_output=True, text=True, timeout=25)
    print("expected: exit 2 and 'cannot use ...' (nothing measured, malformed pairs file)")
    print("got: exit", p.returncode, "|", (p.stderr.strip().splitlines() or [""])[-1][:150])
    return p.returncode == 1


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
