import os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
SRC = str(Path(__file__).resolve().parents[1] / "src")

# The SDK is not installed here: this stand-in for it refuses a malformed address in its constructor, with an
# exception that is neither ImportError nor RuntimeError, as httpx.InvalidURL is in the real one.
SDK = '''
from urllib.parse import urlsplit
class InvalidURL(Exception): pass
class AsyncOpenAI:
    def __init__(self, *, api_key, base_url, max_retries):
        try:
            urlsplit(base_url or "").port
        except ValueError as e:
            raise InvalidURL(str(e))
'''
tmp = tempfile.mkdtemp()
try:
    Path(tmp, "openai.py").write_text(SDK)
    Path(tmp, "pairs.toml").write_text('paraphrases = [["a", "b"]]\nunrelated = [["a", "c"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.pathsep.join([SRC, tmp]), PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", f"{tmp}/pairs.toml",
                        "--base-url", "http://localhost:port/v1"], env=env, cwd=tmp, capture_output=True, text=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("expected: exit 2 (nothing measured because of the setup), or 3; never 1, 'the model does not separate them'")
print("got: exit", p.returncode, "| stdout:", repr(p.stdout), "| last line of stderr:", p.stderr.strip().splitlines()[-1])
bad = p.returncode == 1 and "verdict" not in p.stdout
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
