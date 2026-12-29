"""A setup error raised by the SDK's constructor exits with 1, the code for 'the model does not separate them'."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
tmp = tempfile.mkdtemp()
try:
    # A stand-in for the provider's SDK (not installed here): like the real one, its constructor parses base_url and
    # raises an exception of its own, derived from Exception, before any call.
    with open(os.path.join(tmp, "openai.py"), "w") as f:
        f.write("class InvalidURL(Exception): pass\n"
                "class AsyncOpenAI:\n"
                "    def __init__(self, *, api_key=None, base_url=None, max_retries=2):\n"
                "        from urllib.parse import urlsplit\n"
                "        try: urlsplit(base_url).port\n"
                "        except ValueError as e: raise InvalidURL(f'Invalid port: {e}')\n")
    pairs = os.path.join(tmp, "pairs.toml")
    with open(pairs, "w") as f:
        f.write('paraphrases = [["a b", "a c"]]\nunrelated = [["a b", "x y"]]\n')
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--base-url",
                        "http://localhost:80a0/v1"], capture_output=True, text=True, cwd=tmp,
                       env={**os.environ, "PYTHONPATH": SRC + os.pathsep + tmp, "OPENAI_API_KEY": "k"})
finally:
    shutil.rmtree(tmp)
print("stdout:", repr(p.stdout)); print("stderr, last line:", p.stderr.strip().splitlines()[-1:])
print("expected: exit code 2 (nothing measured because of the setup), or 3")
print("got     : exit code", p.returncode)
sys.exit(1 if p.returncode == 1 and not p.stdout else 0)
