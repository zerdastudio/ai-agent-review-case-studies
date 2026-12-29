"""calibrate CLI: a wrong --base-url (or proxy setting) that the SDK refuses at construction exits with 1."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, SRC)

# A stand-in for the SDK (not installed here): like the real client, it refuses a malformed URL in its constructor,
# with an exception of its own that is a plain Exception (httpx.InvalidURL).
SDK = '''
from urllib.parse import urlsplit
class InvalidURL(Exception): pass
class AsyncOpenAI:
    def __init__(self, api_key=None, base_url=None, max_retries=2):
        try:
            urlsplit(base_url or "https://api.example/v1").port
        except ValueError as e:
            raise InvalidURL(f"Invalid port: {e}")
'''
d = tempfile.mkdtemp()
try:
    with open(os.path.join(d, "openai.py"), "w") as f:
        f.write(SDK)
    pairs = os.path.join(d, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="unused", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=SRC + os.pathsep + d)
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url",
                        "http://localhost:80a0/v1"], env=env, cwd=d, capture_output=True, text=True, timeout=25)
finally:
    shutil.rmtree(d)
print("expected: exit code 2 (nothing measured because of the setup), or at least 3; never 1, 'the model does not separate them'")
print(f"got: exit code {p.returncode}, stdout {p.stdout!r}, last line of stderr: {p.stderr.strip().splitlines()[-1][:120]}")
sys.exit(1 if p.returncode == 1 else 0)
