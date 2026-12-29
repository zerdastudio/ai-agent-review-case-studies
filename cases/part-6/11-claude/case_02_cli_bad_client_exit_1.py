"""The SDK refuses the setup (a malformed --base-url) while the client is built: exit 1, "the model does not separate"."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
TMP = tempfile.mkdtemp()
# A stand-in for the provider's SDK: like the real one (httpx.InvalidURL is a plain Exception), it refuses the URL
# when the client is built, before any request.
SDK = '''
class InvalidURL(Exception):
    pass

class AsyncOpenAI:
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        if base_url and not base_url.startswith(("http://", "https://")) or "[" in (base_url or ""):
            raise InvalidURL(f"Invalid URL: {base_url!r}")
'''
try:
    with open(os.path.join(TMP, "openai.py"), "w") as f:
        f.write(SDK)
    pairs = os.path.join(TMP, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n')
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([SRC, TMP]), OPENAI_API_KEY="x")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url", "http://[bad/v1"],
                       env=env, cwd=TMP, capture_output=True, text=True, timeout=25)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("expected: exit code 2 (setup) or 3 (calls failed): nothing was measured")
print("got     : exit code", p.returncode, "|", (p.stderr.strip().splitlines() or [""])[-1])
bad = p.returncode == 1 and "InvalidURL" in p.stderr and not p.stdout
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
