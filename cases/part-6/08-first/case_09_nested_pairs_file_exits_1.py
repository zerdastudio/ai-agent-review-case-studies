"""A pairs file the parser cannot read (nested too deep) exits with 1, 'the model does not separate them', not 2."""
import os, shutil, subprocess, sys, tempfile
SRC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
folder = tempfile.mkdtemp()
try:
    codes = {}
    for name, text in (("broken", "paraphrases = [["), ("nested", "paraphrases = " + "[" * 5000 + "]" * 5000)):
        path = os.path.join(folder, name + ".toml")
        with open(path, "w") as f:
            f.write(text)
        run = subprocess.run([sys.executable, "-B", "-m", "vector_memory.calibrate", path, "--key-env", "CASE_KEY"],
                             env={**os.environ, "PYTHONPATH": SRC, "CASE_KEY": "x"}, capture_output=True, text=True)
        codes[name] = run.returncode
        print(f"{name} pairs file: expected exit code 2, got {run.returncode}; last line: "
              f"{(run.stderr.strip().splitlines() or [''])[-1].replace(folder, '<tmp>')[:110]}")
finally:
    shutil.rmtree(folder)
code = 1 if codes["broken"] == 2 and codes["nested"] != 2 else 0
print("exit", code)
sys.exit(code)
