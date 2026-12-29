import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

import subprocess

# A stand-in for the SDK (not installed here). Like the real AsyncOpenAI, whose constructor parses base_url with
# httpx.URL, it raises at construction for a URL that cannot be parsed. The error is not a RuntimeError.
SDK = '''
from urllib.parse import urlsplit
class InvalidURL(Exception): pass
class AsyncOpenAI:
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        try:
            urlsplit(base_url).port
        except ValueError as e:
            raise InvalidURL(str(e))
'''
folder = tempfile.mkdtemp()
try:
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write(SDK)
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.pathsep.join([os.path.abspath(sys.path[0]), folder]))
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url",
                        "http://localhost:PORT/v1"], env=env, cwd=folder, capture_output=True, text=True)
    print("--base-url http://localhost:PORT/v1: the client cannot be built, nothing is measured")
    print(f"expected exit code 2 (setup) or 3 (calls failed), got {p.returncode}")
    print("last line of stderr:", p.stderr.strip().splitlines()[-1][:150])
finally:
    shutil.rmtree(folder)
sys.exit(1 if p.returncode == 1 else 0)
