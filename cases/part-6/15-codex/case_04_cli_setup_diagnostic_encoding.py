import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import vector_memory
from vector_memory.calibrate import main


def reproduce(folder):
    pairs = folder / "pairs.toml"
    pairs.write_text('paraphrases = [["顧客"]]\nunrelated = [["a", "b"]]\n', encoding="utf-8")
    env = dict(os.environ, CASE_KEY="offline")
    child = subprocess.run(
        [sys.executable, "-B", __file__, "--child", str(pairs)],
        env=env, capture_output=True, text=True, timeout=5,
    )
    print("Expected: exit 2 with an escaped diagnostic for the malformed pair")
    print("Got: exit", child.returncode)
    print(child.stdout.rstrip() or child.stderr.rstrip())
    return child.returncode == 1 and "UnicodeEncodeError:" in child.stdout


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        sys.stderr.reconfigure(encoding="ascii", errors="strict")
        try:
            sys.exit(main([sys.argv[2], "--key-env", "CASE_KEY"]))
        except UnicodeEncodeError as error:
            print(f"{type(error).__name__}: {error}", flush=True)
            raise
    folder = Path(tempfile.mkdtemp())
    try:
        sys.exit(int(reproduce(folder)))
    finally:
        shutil.rmtree(folder)
