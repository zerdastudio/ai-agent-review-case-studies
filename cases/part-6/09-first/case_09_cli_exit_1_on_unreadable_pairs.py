"""calibrate exits with 1 ("the model does not separate them") on a pairs file that it cannot parse."""
import os, shutil, subprocess, sys, tempfile
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
folder = tempfile.mkdtemp()
try:
    codes = {}
    for name, text in (("broken syntax", "paraphrases = [["), ("nested too deep", "paraphrases = " + "[" * 20000)):
        path = os.path.join(folder, "pairs.toml")
        with open(path, "w") as f:
            f.write(text)
        env = dict(os.environ, PYTHONPATH=os.path.abspath(src), OPENAI_API_KEY="not-used")
        run = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path], env=env,
                             capture_output=True, text=True, timeout=25)
        codes[name] = run.returncode
        print(f"{name}: exit {run.returncode}, last line: {run.stderr.strip().splitlines()[-1][:110]}")
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("expected: exit 2 for both, nothing was measured because of the pairs file")
bad = codes["nested too deep"] == 1
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
