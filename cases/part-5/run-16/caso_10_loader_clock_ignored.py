"""load_router(clock=...) is accepted, but the budgets, breaker and key limits it builds stay on real time."""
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
[models.a]
provider = "one"
input_per_m = 1.0
output_per_m = 10.0
[roles.r]
chain = ["a"]
budget_usd = 0.012
window_hours = 1
''')
    clock = Clock()
    router = load_router(path, env={"KEY_ONE": "k"}, clock=clock,
                         transports={"one": FakeTransport({"a": [Response("A", Usage(input=1000, output=100))]})})
    asyncio.run(router.complete("r", MSG))          # $0.002 spent; the next worst case, about $0.0103, does not fit
    clock.t += 2 * 3600                             # two hours on the given clock: the 1 h window is over
    try:
        got = "answer from " + asyncio.run(router.complete("r", MSG)).key
    except BudgetExhausted as e:
        got = f"BudgetExhausted: {e}"
    return finish("answer from a (the window ended an hour ago on the clock given to load_router)", got,
                  got != "answer from a")


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
