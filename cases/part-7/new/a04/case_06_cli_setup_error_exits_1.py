import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
logging.disable(logging.CRITICAL)
import subprocess

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
folder = tempfile.mkdtemp()
try:
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:           # unreadable for the TOML parser: nested too deep
        f.write("paraphrases = " + "[" * 100000 + "]" * 100000 + "\n")
    env = {**os.environ, "PYTHONPATH": os.path.join(root, "src"), "OPENAI_API_KEY": "x"}
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=env, cwd=folder,
                       capture_output=True, text=True, timeout=25)
    print("expected: exit code 2 (nothing measured: an unreadable pairs file)")
    print("got: exit code", p.returncode, "| last line of stderr:", (p.stderr.strip().splitlines() or [""])[-1][:150])
finally:
    shutil.rmtree(folder, ignore_errors=True)
sys.exit(int(p.returncode == 1))
