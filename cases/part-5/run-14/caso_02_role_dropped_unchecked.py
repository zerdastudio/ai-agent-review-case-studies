import sys
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router.config import build_router

conf = {
    "providers": {"here": {"api_key_env": "HERE"}, "later": {"api_key_env": "LATER"}},
    "models": {"a": {"provider": "here", "input_per_m": 1, "output_per_m": 1},
               "b": {"provider": "later", "input_per_m": 1, "output_per_m": 1}},
    "roles": {"ok": {"chain": ["a"], "budget_usd": 1},
              "waiting": {"chain": ["b"], "budget_usd": -5, "window_hours": -1}},
}
print("expected: ValueError for role 'waiting' (budget_usd = -5) although LATER is not set yet")
try:
    build_router(conf, env={"HERE": "k1"})
except ValueError as e:
    print("got: ValueError:", e)
    sys.exit(0)
print("got: router built, no error")
try:
    build_router(conf, env={"HERE": "k1", "LATER": "k2"})
except ValueError as e:
    print("the day LATER is set, the whole router fails to build:", e)
sys.exit(1)
