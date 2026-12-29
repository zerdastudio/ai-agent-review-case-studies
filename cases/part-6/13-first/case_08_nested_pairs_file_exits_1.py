"""A pairs file nested too deep gives a traceback and exit code 1 instead of 2."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
logging.disable(logging.CRITICAL)
import subprocess


def main(folder):
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write("paraphrases = " + "[" * 5000 + "]" * 5000 + '\nunrelated = [["c", "d"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=sys.path[0])
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs],
                       env=env, cwd=folder, capture_output=True, text=True)
    print("expected exit code: 2 (an unusable pairs file, nothing measured)")
    print("got:", p.returncode, "| last line of stderr:", (p.stderr.strip().splitlines() or [""])[-1][:150])
    return p.returncode == 1 and "Traceback" in p.stderr


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        bad = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)
