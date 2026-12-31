"""A client that cannot be built makes the CLI exit with 1, 'measured: not separated'."""
import asyncio, os, shutil, sqlite3, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.dont_write_bytecode = True

import subprocess

def finish(tmp, expected, got, defect):
    shutil.rmtree(tmp, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "ok")
    sys.exit(1 if defect else 0)


# A stand-in for the openai SDK (the network is never used): like the real client, its constructor refuses a base_url
# it cannot parse, with an exception of its own that is neither ImportError nor RuntimeError.
STUB = '''
from urllib.parse import urlsplit
class InvalidURL(Exception): pass
class AsyncOpenAI:
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        try:
            urlsplit(base_url or "").port
        except ValueError as e:
            raise InvalidURL(str(e)) from None
'''
tmp = tempfile.mkdtemp()
Path(tmp, "openai.py").write_text(STUB)
root = Path(__file__).resolve().parent.parent
env = dict(os.environ, OPENAI_API_KEY="k", PYTHONPATH=os.pathsep.join([str(root / "src"), tmp]))
p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", str(root / "examples" / "pairs.toml"),
                    "--base-url", "https://localhost:port/v1"], env=env, cwd=tmp, capture_output=True, text=True)
print("stdout:", repr(p.stdout), "| last line of stderr:", p.stderr.strip().splitlines()[-1:])
finish(tmp, "exit 2 (setup) or 3 (could not measure): nothing was measured", f"exit {p.returncode}", p.returncode not in (2, 3))
