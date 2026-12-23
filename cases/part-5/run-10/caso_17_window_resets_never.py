"""a role with a window says it resets "never" when its first call does not fit"""
import asyncio, logging, os, shutil, sys, tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import (ChainExhausted, CircuitBreaker, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget,
                        Router, TransportError, Usage)

logging.disable(logging.CRITICAL)
MSG = [{"role": "user", "content": "hello"}]
TMP = tempfile.mkdtemp()


class Clock:
    t = 1000.0

    def __call__(self):
        return self.t

    async def sleep(self, seconds):
        self.t += seconds


def build(chains, transports, clock, *, threshold=1, max_chain=5, window=None, on_attempt=None, pools=None):
    keys = list(dict.fromkeys(k for c in chains.values() for k in c))
    models = {k: ModelSpec(k, "p-" + k, "model-" + k, input_per_m=1.0, output_per_m=10.0) for k in keys}
    all_pools = {"p-" + k: KeyPool("p-" + k, [("key-" + k, "secret-" + k)], clock=clock, sleep=clock.sleep)
                 for k in keys}
    all_pools.update(pools or {})
    return Router(models=models, chains=chains, budgets={r: RoleBudget(100.0, window, clock=clock) for r in chains},
                  pools=all_pools, transports={"p-" + k: transports[k] for k in keys}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def finish(expected, got, defect):
    shutil.rmtree(TMP, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    sys.exit(1 if defect else 0)


from llm_router import BudgetExhausted

clock = Clock()
fake = FakeTransport({"a": [Response("A", Usage(10, output=5))]})
router = build({"r": ["a"]}, {"a": fake}, clock)
router.budgets["r"] = RoleBudget(0.001, 3600, clock=clock)      # the worst case of one call is about $0.0103
try:
    asyncio.run(router.complete("r", MSG))
    error, resets = "no error", 0
except BudgetExhausted as e:
    error, resets = str(e), e.resets_in
finish("an error that does not say that a one-hour window never resets", f"{error} (resets_in={resets})",
       resets is None and "never" in error)
