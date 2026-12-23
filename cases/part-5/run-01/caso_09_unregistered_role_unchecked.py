import sys, os
sys.path.insert(0, os.path.abspath("src"))
from llm_router.config import build_router

conf = {"providers": {"later": {"api_key_env": "LATER_KEY"}, "now": {"api_key_env": "NOW_KEY"}},
        "models": {"x": {"provider": "later", "input_per_m": 1, "output_per_m": 1},
                   "y": {"provider": "now", "input_per_m": 1, "output_per_m": 1}},
        "roles": {"works": {"chain": ["y"], "budget_usd": 1}, "waiting": {"chain": ["x"], "budget_usd": -5}}}
print("expected: the cap of -5 is refused when the router is built, key set or not")
try:
    router = build_router(conf, env={"NOW_KEY": "k"})
except ValueError as e:
    print("got: refused:", e); sys.exit(0)
print("got: built, roles =", router.roles)
try:
    build_router(conf, env={"NOW_KEY": "k", "LATER_KEY": "k2"})
except ValueError as e:
    print("     once LATER_KEY is set:", e); sys.exit(1)
sys.exit(0)
