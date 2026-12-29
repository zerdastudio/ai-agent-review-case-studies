"""A setup error the command line does not catch ends in a traceback and exit code 1: 'the model does not separate'.
The openai SDK is not installed here, so its client is a stand-in that refuses a malformed base_url as the real one
does. The second probe needs no stand-in: a pairs file nested too deeply for tomllib."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
SDK = '''
class InvalidURL(Exception): pass          # httpx.InvalidURL is a plain Exception too
class AsyncOpenAI:
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        from urllib.parse import urlsplit
        try: urlsplit(base_url or "https://x/v1").port
        except ValueError as e: raise InvalidURL(str(e))
'''
tmp = tempfile.mkdtemp()
try:
    os.mkdir(os.path.join(tmp, "sdk"))
    good, deep = os.path.join(tmp, "good.toml"), os.path.join(tmp, "deep.toml")
    for path, text in ((os.path.join(tmp, "sdk", "openai.py"), SDK),
                       (good, 'paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n'),
                       (deep, "paraphrases = " + "[" * 5000 + "]" * 5000 + "\n")):
        with open(path, "w") as f:
            f.write(text)
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.pathsep.join([SRC, os.path.join(tmp, "sdk")]))
    codes = {}
    for name, args in (("malformed --base-url", [good, "--base-url", "https://host:port/v1"]),
                       ("unusable pairs file", [deep])):
        p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", *args], env=env, cwd=tmp,
                           capture_output=True, text=True)
        codes[name] = p.returncode
        print(f"{name}: expected exit 2 (nothing measured because of the setup), got exit {p.returncode}; "
              f"stdout {p.stdout!r}, last line of stderr: {(p.stderr.strip().splitlines() or [''])[-1][:110]!r}")
finally:
    shutil.rmtree(tmp)
sys.exit(1 if 1 in codes.values() else 0)
