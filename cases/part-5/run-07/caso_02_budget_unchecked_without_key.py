"""A role whose provider has no key yet is dropped before its budget and window are checked."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import build_router

def conf(role):
    return {"providers": {"on": {"api_key_env": "ON"}, "off": {"api_key_env": "OFF"}},
            "models": {"a": {"provider": "on", "input_per_m": 1, "output_per_m": 1},
                       "b": {"provider": "off", "input_per_m": 1, "output_per_m": 1}},
            "roles": {"ok": {"chain": ["a"], "budget_usd": 1}, "later": {"chain": ["b"], **role}}}

defect = False
for label, role in (("no budget_usd", {}), ("negative budget_usd", {"budget_usd": -5}),
                    ("negative window_hours", {"budget_usd": 1, "window_hours": -1})):
    print(f"{label}: expected ValueError when the router is built, key set or not")
    for env in ({"ON": "k1"}, {"ON": "k1", "OFF": "k2"}):
        state = "set" if "OFF" in env else "not set"
        try:
            build_router(conf(role), env=env)
        except ValueError as e:
            print(f"  key {state}: got ValueError: {e}")
        else:
            print(f"  key {state}: got a router, mistake not reported")
            defect = True
sys.exit(1 if defect else 0)
