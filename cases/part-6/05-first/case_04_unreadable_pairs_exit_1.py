import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging
logging.disable(logging.CRITICAL)

import subprocess

folder = tempfile.mkdtemp()
try:
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write("paraphrases = " + "[" * 5000 + "]" * 5000 + "\n")
    env = dict(os.environ, OPENAI_API_KEY="test", PYTHONPATH=os.path.abspath(sys.path[0]))
    p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs], env=env, cwd=folder,
                       capture_output=True, text=True)
    print("pairs file that is not made of pairs (too deeply nested to be read): nothing is measured")
    print(f"expected exit code 2 (setup), got {p.returncode}")
    print("last line of stderr:", p.stderr.strip().splitlines()[-1][:150])
finally:
    shutil.rmtree(folder)
sys.exit(1 if p.returncode == 1 else 0)
