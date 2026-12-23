"""A role whose models' provider has no key yet is dropped before its budget is checked: a missing or invalid
budget_usd is accepted today and breaks the build on the day the key is set."""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import FakeTransport
from llm_router.base import Response, Usage
from llm_router.config import build_router

tmp = tempfile.mkdtemp()
try:
    def conf(bad_budget):
        return {"router": {},
                "providers": {"ok": {"api_key_env": ["OK_KEY"]}, "later": {"api_key_env": ["LATER_KEY"]}},
                "models": {"a": {"provider": "ok", "input_per_m": 1.0, "output_per_m": 1.0},
                           "b": {"provider": "later", "input_per_m": 1.0, "output_per_m": 1.0}},
                "roles": {"main": {"chain": ["a"], "budget_usd": 1.0},
                          "future": {"chain": ["b"], "budget_usd": bad_budget}}}
    t = {"ok": FakeTransport({"a": [Response("x", Usage())]}), "later": FakeTransport({"b": [Response("y", Usage())]})}
    print("expected: budget_usd = -5 on role 'future' refused (ValueError) whether or not LATER_KEY is set")
    results = {}
    for label, env in (("LATER_KEY unset", {"OK_KEY": "k1"}), ("LATER_KEY set", {"OK_KEY": "k1", "LATER_KEY": "k2"})):
        try:
            build_router(conf(-5), env=env, transports=t)
            results[label] = "built"
        except ValueError as e:
            results[label] = f"ValueError: {e}"
    print("got:     ", results)
    sys.exit(1 if results["LATER_KEY unset"] == "built" and results["LATER_KEY set"] != "built" else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
