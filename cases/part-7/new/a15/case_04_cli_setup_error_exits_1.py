"""A pairs file nested too deeply to be parsed ends in a traceback and exit code 1 (\"does not separate\"), not 2."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import subprocess


def main(folder):
    path = os.path.join(folder, "pairs.toml")
    with open(path, "w") as f:
        f.write("paraphrases = " + "[" * 5000 + "]" * 5000 + '\nunrelated = [["a", "b"]]\n')
    env = dict(os.environ, PYTHONPATH=sys.path[0], OPENAI_API_KEY="unused", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=folder,
                       capture_output=True, text=True, timeout=25)
    print("expected exit code 2 (nothing measured: unreadable pairs file)")
    print("got exit code", p.returncode, "| last line of stderr:", (p.stderr.strip().splitlines() or [""])[-1][:160])
    return p.returncode != 2 and "RecursionError" in p.stderr


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder)
sys.exit(1 if bad else 0)
