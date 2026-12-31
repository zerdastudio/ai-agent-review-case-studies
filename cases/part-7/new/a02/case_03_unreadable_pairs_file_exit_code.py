import asyncio, logging, os, shutil, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.getLogger("vector_memory").addHandler(logging.NullHandler())
import subprocess

folder = tempfile.mkdtemp()
try:
    path = os.path.join(folder, "pairs.toml")
    with open(path, "w") as f:
        f.write("paraphrases = " + "[" * 20000 + "]" * 20000 + "\n")
    env = dict(os.environ, OPENAI_API_KEY="not-used", PYTHONPATH=sys.path[0])
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=folder,
                       capture_output=True, text=True, timeout=25)
finally:
    shutil.rmtree(folder)
print("expected: exit code 2 (an unreadable pairs file, nothing measured)")
print(f"got:      exit code {p.returncode}; last line of stderr: {p.stderr.strip().splitlines()[-1][:120]}")
sys.exit(1 if p.returncode != 2 else 0)
