"""The command line with two setup errors: a malformed --base-url, which the SDK's constructor reports, and a pairs
file the TOML parser gives up on."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
# Stands in for the provider's SDK: its client parses the base URL when built, and raises on a malformed one.
SDK = '''
from urllib.parse import urlsplit
class AsyncOpenAI:
    def __init__(self, *, api_key=None, base_url=None, max_retries=2):
        urlsplit(base_url or "").port
'''
folder = tempfile.mkdtemp()


def cli(toml, *args):
    pairs = os.path.join(folder, "pairs.toml")
    with open(pairs, "w") as f:
        f.write(toml)
    return subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", pairs, *args],
                          capture_output=True, text=True, cwd=folder,
                          env=dict(os.environ, PYTHONPATH=SRC + os.pathsep + folder, OPENAI_API_KEY="k"))


try:
    with open(os.path.join(folder, "openai.py"), "w") as f:
        f.write(SDK)
    runs = {
        "malformed --base-url": cli('paraphrases = [["a", "b"]]\nunrelated = [["c", "d"]]\n',
                                    "--base-url", "http://localhost:80a/v1"),
        "unusable pairs file (nested too deep; no SDK involved)": cli("paraphrases = " + "[" * 5000 + "]" * 5000),
    }
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("expected: exit code 2 both times (nothing was measured because of the setup)")
for name, p in runs.items():
    print(f"got, {name}: exit code {p.returncode}; stdout {p.stdout!r}; stderr ends with:",
          p.stderr.strip().splitlines()[-1][:100])
bad = any(p.returncode == 1 and "verdict" not in p.stdout for p in runs.values())
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
