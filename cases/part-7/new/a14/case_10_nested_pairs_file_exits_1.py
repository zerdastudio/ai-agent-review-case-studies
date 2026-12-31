"""An unreadable pairs file (nested too deep for the TOML parser) ends in a traceback and exit code 1, not 2."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

tmp = tempfile.mkdtemp()
try:
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), OPENAI_API_KEY="not-used")
    def cli(name, content):
        path = os.path.join(tmp, name)
        Path(path).write_text(content)
        p = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env, cwd=tmp,
                           capture_output=True, text=True, timeout=20)
        return p.returncode, (p.stderr.strip().splitlines() or [""])[-1][:110]
    control = cli("broken.toml", "paraphrases = [[")
    got = cli("deep.toml", "paraphrases = " + "[" * 5000 + "]" * 5000 + "\n")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("control, a file cut short:", control)
print("expected: exit 2 for the nested file too: nothing was measured, because of the pairs file")
print("got:      exit", got[0], "|", got[1])
defect = control[0] == 2 and got[0] != 2
print("DEFECT" if defect else "ok")
sys.exit(1 if defect else 0)
