"""A pairs file that cannot be read must exit 2 (setup), not 1 (measured: does not separate)."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
from vector_memory import *
import subprocess
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")

async def go(path):
    pairs = path + ".toml"
    codes = {}
    for name, text in (("broken TOML", "paraphrases = [["), ("lists nested too deep", "paraphrases = " + "[" * 20000 + "]" * 20000)):
        with open(pairs, "w") as f:
            f.write(text)
        p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, "--key-env", "FAKE_KEY"],
                           env=dict(os.environ, PYTHONPATH=SRC, FAKE_KEY="x"), capture_output=True, text=True, timeout=20)
        codes[name] = p.returncode
        print(f"{name}: expected exit 2, got {p.returncode}; stderr ends: {p.stderr.strip().splitlines()[-1][:120]}")
    return codes["broken TOML"] == 2 and codes["lists nested too deep"] == 1

tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(os.path.join(tmp, "m.db")))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
