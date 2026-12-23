"""A call that used exactly its reservation is recorded as past it, by a float remainder, with a warning."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
import llm_router
from llm_router import *
from llm_router import CircuitBreaker, KeyPool, RoleBudget
logging.getLogger("llm_router").addHandler(logging.NullHandler())
MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def verdict(expected, got, good):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if not good else "no defect")
    return 0 if good else 1


def make(transport, chain, clock, cap=10.0, window=None, max_chain=5, threshold=1, pools=None, on_attempt=None, **spec):
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, **{"input_per_m": 1.0, "output_per_m": 10.0, **spec.get(k, {})})
              for k in chain}
    pools = pools or {}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: pools.get(k) or KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=clock.sleep)
                         for k in chain},
                  transports={"p-" + k: transport for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def main(tmp):
    clock = Clock()
    logged = []
    class Keep(logging.Handler):
        def emit(self, record): logged.append(record.getMessage())
    logging.getLogger("llm_router").addHandler(Keep())
    wrong = []
    for thinking in range(0, 1025, 16):   # the input estimated for MSG is 17 tokens, the output room 1024: all used
        use = Usage(input=17, output=1024 - thinking, reasoning=thinking)
        router = make(FakeTransport({"a": [Response("A", use)]}), ("a",), clock,
                      a={"input_per_m": 0.15, "output_per_m": 0.6})
        row = asyncio.run(router.complete("r", MSG)).attempts[0]
        if row.over_reserved is not None:
            wrong.append((thinking, row.over_reserved))
    return verdict("17 tokens in and 1024 out fill the reservation exactly: over_reserved None, no warning",
                   f"{len(wrong)} of 65 rows past it, e.g. (thinking, over) {wrong[:2]}; first warning {logged[:1]}", not wrong)


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
