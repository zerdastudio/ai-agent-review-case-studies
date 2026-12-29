import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

source = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(source))
import vector_memory


if __name__ == "__main__":
    folder = Path(tempfile.mkdtemp())
    try:
        pairs = folder / "pairs.toml"
        nested = "[" * 1500 + '"first"' + "]" * 1500
        pairs.write_text(f'paraphrases = [[{nested}, "second"]]\nunrelated = [["a", "b"]]\n',
                         encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(source), VECTOR_CASE_API_KEY="unused")
        result = subprocess.run(
            [sys.executable, "-B", "-m", "vector_memory.calibrate", str(pairs),
             "--key-env", "VECTOR_CASE_API_KEY"],
            cwd=folder, env=env, capture_output=True, text=True, timeout=10,
        )
        print("expected: exit 2 for a malformed pair before loading or calling a provider")
        tail = result.stderr.splitlines()[-1:] or result.stdout.splitlines()[-1:]
        error_name = tail[0].partition(":")[0] if tail else None
        print(f"got: exit {result.returncode}, last diagnostic type={error_name!r}")
        sys.exit(int(result.returncode == 1 and "RecursionError" in result.stderr))
    finally:
        shutil.rmtree(folder)
