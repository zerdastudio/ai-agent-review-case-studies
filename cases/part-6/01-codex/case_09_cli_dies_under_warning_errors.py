"""The documented -m entry point warns before its setup handler can run."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import vector_memory


def run(folder):
    assert Path(vector_memory.__file__).resolve().is_relative_to(SRC)
    pairs = folder / "pairs.toml"
    pairs.write_text('paraphrases = [["one", "two"]]\nunrelated = [["one", "three"]]\n')
    env = dict(os.environ, PYTHONPATH=str(SRC))
    env.pop("VECTOR_MEMORY_CASE_MISSING_KEY", None)
    args = ["-m", "vector_memory.calibrate", str(pairs), "--key-env", "VECTOR_MEMORY_CASE_MISSING_KEY"]
    control = subprocess.run([sys.executable, "-B", "-W", "default", *args], cwd=folder,
                             env=env, capture_output=True, text=True, timeout=7)
    strict = subprocess.run([sys.executable, "-B", "-W", "error", *args], cwd=folder,
                            env=env, capture_output=True, text=True, timeout=7)
    print("Expected both invocations to report the missing API key and exit 2.")
    print(f"Got default warnings exit {control.returncode}: {control.stderr.strip().splitlines()[-1]}")
    print(f"Got warnings-as-errors exit {strict.returncode}: {strict.stderr.strip().splitlines()[-1]}")
    return control.returncode == 2 and strict.returncode != 2 and "found in sys.modules" in strict.stderr


folder = Path(tempfile.mkdtemp())
try:
    sys.exit(run(folder))
finally:
    shutil.rmtree(folder)
