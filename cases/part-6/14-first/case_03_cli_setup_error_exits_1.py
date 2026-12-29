import asyncio, os, shutil, sqlite3, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)
from vector_memory import *

# The provider's SDK is replaced by a stand-in whose client refuses a malformed base_url in its constructor, as the
# real one does (httpx.InvalidURL, an Exception). The library's own OpenAIEmbedder and main() run unchanged.
import subprocess
SDK = '''class InvalidURL(Exception): pass
class AsyncOpenAI:
    def __init__(self, api_key=None, base_url=None, max_retries=0):
        if base_url and not base_url.rsplit(":", 1)[-1].split("/")[0].isdigit():
            raise InvalidURL("Invalid port: " + base_url)
'''
tmp = tempfile.mkdtemp()
try:
    open(os.path.join(tmp, "openai.py"), "w").write(SDK)
    pairs = os.path.join(tmp, "pairs.toml")
    open(pairs, "w").write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="k", PYTHONPATH=os.pathsep.join([sys.path[0], tmp]))
    r = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url", "http://localhost:80b0/v1"],
                       env=env, capture_output=True, text=True)
finally: shutil.rmtree(tmp)
print("expected: exit code 2 (or 3): nothing was measured")
print("got     : exit code", r.returncode, "|", r.stderr.strip().splitlines()[-1:])
sys.exit(1 if r.returncode == 1 and "InvalidURL" in r.stderr else 0)
