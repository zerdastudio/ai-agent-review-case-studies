import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import build_router

conf = {"providers": {"on": {"api_key_env": "K_ON"}, "off": {"api_key_env": "K_OFF"}},
        "models": {"a": {"provider": "on", "input_per_m": 1, "output_per_m": 1},
                   "b": {"provider": "off", "input_per_m": 1, "output_per_m": 1}},
        "roles": {"r": {"chain": ["a"], "budget_usd": 1},
                  "later": {"chain": ["b"], "budget_usd": -5}}}

def build(env):
    try:
        build_router(conf, env=env, transports={"on": lambda *a: None, "off": lambda *a: None})
        return "built"
    except ValueError as e:
        return f"ValueError: {e}"

without = build({"K_ON": "x"})
with_key = build({"K_ON": "x", "K_OFF": "y"})
print("expected: budget_usd = -5 is refused both without and with K_OFF set")
print("got without K_OFF:", without)
print("got with K_OFF:   ", with_key)
sys.exit(1 if without == "built" and with_key != "built" else 0)
