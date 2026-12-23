"""A role whose models all drop out (its provider's key is not set yet) is not checked: a negative budget_usd, or a
missing one, is accepted until the day the key is set, and then the router refuses to build."""
import os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from llm_router import FakeTransport, load_router  # noqa: E402

tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "router.toml")
    with open(path, "w") as f:
        f.write('''
[providers.one]
api_key_env = "ONE_KEY"
[providers.two]
api_key_env = "TWO_KEY"
[models.a]
provider = "one"
input_per_m = 1.0
output_per_m = 1.0
[models.b]
provider = "two"
input_per_m = 1.0
output_per_m = 1.0
[roles.ok]
chain = ["a"]
budget_usd = 1.0
[roles.later]
chain = ["b"]
budget_usd = -5.0
window_hours = -3
''')
    fake = FakeTransport({})
    tr = {"one": fake, "two": fake}

    def build(env):
        try:
            r = load_router(path, env=env, transports=tr)
            return f"built (roles {r.roles})"
        except ValueError as e:
            return f"ValueError: {e}"
    with_key = build({"ONE_KEY": "k1", "TWO_KEY": "k2"})
    without = build({"ONE_KEY": "k1"})
    print("expected: budget_usd = -5 refused when the router is built, whether TWO_KEY is set or not")
    print(f"got with TWO_KEY set:    {with_key}")
    print(f"got with TWO_KEY absent: {without}")
    sys.exit(0 if without.startswith("ValueError") else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
