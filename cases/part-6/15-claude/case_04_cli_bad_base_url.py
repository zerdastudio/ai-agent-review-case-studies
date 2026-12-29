import os, shutil, subprocess, sys, tempfile
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
# Stand-in for the SDK (not installed here): like the real client, it parses base_url when it is built, and refuses
# a bad one with an error that is neither ImportError nor RuntimeError (httpx.InvalidURL is a plain Exception).
SDK = '''
from urllib.parse import urlsplit
class InvalidURL(Exception): pass
class AsyncOpenAI:
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        try: urlsplit(base_url or "").port
        except ValueError as e: raise InvalidURL(f"Invalid port: {e}") from None
'''
tmp = tempfile.mkdtemp()
try:
    with open(os.path.join(tmp, "openai.py"), "w") as f:
        f.write(SDK)
    pairs = os.path.join(tmp, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([SRC, tmp]), CASE_KEY="x")
    r = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--key-env", "CASE_KEY",
                        "--base-url", "https://backup.example:80a/v1"], env=env, capture_output=True, text=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("expected: exit code 2 (nothing measured because of the setup)")
print("got     : exit code", r.returncode, "-", r.stderr.strip().splitlines()[-1])
print("traceback:", "Traceback" in r.stderr, "- report printed:", bool(r.stdout.strip()))
bad = r.returncode == 1 and not r.stdout.strip()
print("DEFECT" if bad else "ok")
sys.exit(bad)
