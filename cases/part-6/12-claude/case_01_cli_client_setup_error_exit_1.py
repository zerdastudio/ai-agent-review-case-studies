"""The SDK refuses its setup (a bad --base-url): the command exits with 1, the code of a measured verdict."""
import asyncio, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def main(folder):
    import contextlib, io, subprocess
    # a stand-in for the openai SDK: like the real one, its constructor refuses a base_url it cannot parse
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write("class InvalidURL(Exception): pass\n"
                "class AsyncOpenAI:\n"
                "    def __init__(self, *, base_url=None, **kw):\n"
                "        raise InvalidURL(f'Invalid port: {base_url}')\n")
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=os.pathsep.join([sys.path[0], folder]))
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url", "http://host:port/v1"],
                       capture_output=True, text=True, env=env, cwd=folder)
    print("expected: exit 2 (nothing measured because of the setup)")
    print("got: exit", p.returncode, "|", p.stderr.strip().splitlines()[-1])
    return p.returncode == 1 and "InvalidURL" in p.stderr


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
