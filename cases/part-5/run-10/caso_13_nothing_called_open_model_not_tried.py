"""a request whose models are all skipped fails without calling any"""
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


clock = Clock()
fake = FakeTransport({"a": [Response("A", Usage(10, output=5))], "m": [Response("M", Usage(10, output=5))]})
pool = KeyPool("p-a", [("k", "s")], rpm=1, max_wait=0, clock=clock, sleep=clock.sleep)
pool.credentials[0].take(1)              # a's key has no request left this minute
router = build({"r": ["a", "m"]}, {"a": fake, "m": fake}, clock, pools={"p-a": pool})
router.breaker.failure("m")              # m is open
try:
    got = "answer from " + asyncio.run(router.complete("r", MSG)).key
except ChainExhausted as e:
    got = f"ChainExhausted {[(a.key, a.outcome) for a in e.attempts]}"
finish("answer from m (every model was skipped, so all are tried)", f"{got}; calls sent {fake.calls}", not fake.calls)
