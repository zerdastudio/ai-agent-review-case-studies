"""A role's bad cap or window is accepted while its provider has no key, and refused the day the key is set."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import *
from llm_router import KeyPool, RoleBudget, CircuitBreaker

MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self):
        return self.t
    async def sleep(self, s):
        self.t += s


def build(transport, clock, chain, **kw):
    """One provider and one key per model, everything on the same hand-moved clock."""
    limits = kw.pop("limits", {})
    window = kw.pop("window", 3600)
    sleep = kw.pop("sleep", clock.sleep)
    max_wait = kw.pop("max_wait", 10.0)
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(1.0, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=sleep, max_wait=max_wait,
                                           **limits.get(k, {})) for k in chain},
                  transports={"p-" + k: transport for k in chain},
                  breaker=CircuitBreaker(3, 60, clock=clock), clock=clock, **kw)


def ok(text="fine", **kw):
    return Response(text, Usage(input=1000, output=100), **kw)


def main(folder):
    import logging
    from llm_router import build_router
    logging.getLogger("llm_router").addHandler(logging.NullHandler())

    def build_with(role, env):
        conf = {"providers": {"p": {"api_key_env": "KEY_P"}, "q": {"api_key_env": "KEY_Q"}},
                "models": {"a": {"provider": "p", "input_per_m": 1.0, "output_per_m": 1.0},
                           "b": {"provider": "q", "input_per_m": 1.0, "output_per_m": 1.0}},
                "roles": {"fine": {"chain": ["a"], "budget_usd": 1.0}, "review": {"chain": ["b"], **role}}}
        try:
            return "built", [w for w in build_router(conf, env=env).warnings if "budget" in w or "window" in w]
        except ValueError as e:
            return "refused", str(e)

    got, defect = [], False
    for role in ({"budget_usd": -5}, {}, {"budget_usd": 1.0, "window_hours": -3}):
        before = build_with(role, {"KEY_P": "x"})
        after = build_with(role, {"KEY_P": "x", "KEY_Q": "y"})
        got.append(f"\n  {role}: without q's key {before}; with it {after}")
        defect = defect or (before[0] == "built" and not before[1] and after[0] == "refused")
    return "each mistake is refused (or at least reported) with and without q's key", "".join(got), defect


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        expected, got, defect = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    sys.exit(1 if defect else 0)
