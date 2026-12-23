"""A bad cap in a role whose provider has no key yet is not refused; it fails the day the key is set."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
import llm_router
from llm_router import *
logging.disable(logging.CRITICAL)
MSG = [{"role": "user", "content": "hello"}]
OK = Usage(input=1000, output=100)


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def router_of(transport, chain, clock, *, cap=10.0, window=3600.0, on_attempt=None, max_chain=5, threshold=3):
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "secret-" + k)], clock=clock, sleep=clock.sleep)
                         for k in chain},
                  transports={"p-" + k: transport for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def finish(expected, got, bad):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if bad else "no defect")
    return 1 if bad else 0


def main(folder):
    path = os.path.join(folder, "router.toml")
    with open(path, "w") as f:
        f.write('''
[providers.one]
api_key_env = "KEY_ONE"
[providers.two]
api_key_env = "KEY_TWO"
[models.m1]
provider = "one"
input_per_m = 1.0
output_per_m = 1.0
[models.m2]
provider = "two"
input_per_m = 1.0
output_per_m = 1.0
[roles.good]
chain = ["m1"]
budget_usd = 1.0
[roles.bad]
chain = ["m2"]
budget_usd = -5.0
''')

    def build(env):
        try:
            load_router(path, env=env)
            return "built"
        except ValueError as e:
            return f"ValueError: {e}"
    without, with_key = build({"KEY_ONE": "k1"}), build({"KEY_ONE": "k1", "KEY_TWO": "k2"})
    return finish("budget_usd = -5 refused in both cases",
                  f"KEY_TWO not set: {without}; KEY_TWO set: {with_key}",
                  without == "built" and with_key != "built")


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
