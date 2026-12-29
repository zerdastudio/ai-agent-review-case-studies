import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.dont_write_bytecode = True
import logging
logging.disable(logging.CRITICAL)
import subprocess

d = tempfile.mkdtemp()
try:
    path = os.path.join(d, "pairs.toml")
    with open(path, "w") as f:
        f.write('paraphrases = [["a", "b"]]\nunrelated = ' + "[" * 5000 + "]" * 5000 + "\n")
    env = dict(os.environ, OPENAI_API_KEY="unused", PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=os.path.abspath(sys.path[0]))
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=d,
                       capture_output=True, text=True, timeout=25)
finally:
    shutil.rmtree(d)
print("expected: exit code 2, a malformed pairs file, nothing measured")
print(f"got: exit code {p.returncode}, last line of stderr: {p.stderr.strip().splitlines()[-1][:120]}")
sys.exit(1 if p.returncode == 1 else 0)
