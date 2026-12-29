"""A setup error raised by the client's constructor (a malformed --base-url) leaves the CLI with 1, the code for 'the model does not separate them'."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import subprocess

# A stand-in for the SDK, which is not installed: like the real one, it parses base_url when it is built.
SDK = '''
from urllib.parse import urlsplit
class AsyncOpenAI:
    def __init__(self, api_key=None, base_url=None, max_retries=2):
        urlsplit(base_url or "https://api.example")
'''


def main(folder):
    os.mkdir(os.path.join(folder, "sdk"))
    with open(os.path.join(folder, "sdk", "openai.py"), "w") as f:
        f.write(SDK)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.pathsep.join([sys.path[0], os.path.join(folder, "sdk")]))
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url", "http://[bad/v1"],
                       env=env, cwd=folder, capture_output=True, text=True)
    print("expected exit code: 2 (nothing was measured because of the setup)")
    print("got:", p.returncode, "| last line of stderr:", (p.stderr.strip().splitlines() or [""])[-1])
    return p.returncode == 1 and "Traceback" in p.stderr


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
