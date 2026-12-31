"""The model separates the pairs, but the report cannot be written (reader gone): the exit code says it does not."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
SRC = str(Path(__file__).resolve().parents[1] / "src")
CHILD = '''
import sys
sys.path.insert(0, sys.argv.pop(1))
import vector_memory.embedders as e
from vector_memory.calibrate import main
class Offline(e.HashingEmbedder):            # stands in for the provider only
    def __init__(self, model, **kw): super().__init__(256)
e.OpenAIEmbedder = Offline
raise SystemExit(main(sys.argv[1:]))
'''
folder = Path(tempfile.mkdtemp())
try:
    pairs = folder / "pairs.toml"
    pairs.write_text('paraphrases = [["client pays monthly", "client pays invoices monthly"]]\n'
                     'unrelated = [["client pays monthly", "database resets nightly"]]\n')
    env = dict(os.environ, OPENAI_API_KEY="x", PYTHONUNBUFFERED="1")
    cmd = [sys.executable, "-B", "-c", CHILD, SRC, str(pairs)]
    control = subprocess.run(cmd, env=env, capture_output=True, text=True)
    print("control, output read:", control.returncode, "|", control.stdout.strip().splitlines()[-1])
    r, w = os.pipe()
    os.close(r)                              # like `calibrate ... | head -0`: nobody reads
    broken = subprocess.run(cmd, env=env, stdout=w, stderr=subprocess.PIPE, text=True)
    os.close(w)
finally:
    shutil.rmtree(folder)
print("expected: any code but 1 (1 = measured, the model does not separate the pairs)")
print("got:", broken.returncode, "|", broken.stderr.strip().splitlines()[-1:])
bad = control.returncode == 0 and broken.returncode == 1
print("DEFECT" if bad else "ok")
sys.exit(bad)
