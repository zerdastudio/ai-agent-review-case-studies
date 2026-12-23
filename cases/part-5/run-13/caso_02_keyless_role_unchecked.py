"""A role whose provider has no key yet is dropped without its cap and window being checked."""
import sys, tempfile, shutil, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import load_router

TOML = """
[providers.set]
api_key_env = "SET_KEY"
[providers.unset]
api_key_env = "UNSET_KEY"
[models.a]
provider = "set"
input_per_m = 1.0
output_per_m = 1.0
[models.b]
provider = "unset"
input_per_m = 1.0
output_per_m = 1.0
[roles.ok]
chain = ["a"]
budget_usd = 1.0
[roles.later]
chain = ["b"]
budget_usd = -5
window_hours = -1
"""
tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "r.toml")
    open(path, "w").write(TOML)
    print("expected: ValueError at build (budget_usd = -5), even though UNSET_KEY is not set")
    try:
        r = load_router(path, env={"SET_KEY": "s"})
        print("got: router built; roles", r.roles, "warnings", r.warnings)
        code = 1
    except ValueError as e:
        print("got: ValueError", e); code = 0
    try:
        load_router(path, env={"SET_KEY": "s", "UNSET_KEY": "u"})
    except ValueError as e:
        print("the day the key is set:", e)
finally:
    shutil.rmtree(tmp)
sys.exit(code)
