import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import subprocess


async def go(folder):
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:       # malformed: a pair nested far too deep
        f.write("paraphrases = " + "[" * 100000 + "]" * 100000 + '\nunrelated = [["a", "b"]]\n')
    env = dict(os.environ, PYTHONPATH=sys.path[0], OPENAI_API_KEY="not-used")
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=env, cwd=folder,
                       capture_output=True, text=True, timeout=25)
    print("expected: exit code 2 (nothing measured, the pairs file is unusable) and a 'cannot use' message")
    print(f"got:      exit code {p.returncode}; last line: {(p.stderr.strip().splitlines() or [''])[-1][:150]}")
    return p.returncode == 1 and "RecursionError" in p.stderr


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = asyncio.run(go(folder))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
