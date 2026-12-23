"""a model priced 0 and 0 without free = true is accepted with no warning"""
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


from llm_router import build_router

conf = {"router": {"budget_usd": 0.01}, "providers": {"p": {"api_key_env": "K"}},
        "models": {"a": {"provider": "p", "input_per_m": 0, "output_per_m": 0}}, "roles": {"r": {"chain": ["a"]}}}
fake = FakeTransport({"a": [Response("A", Usage(1_000_000, output=1000))]})
try:
    router = build_router(conf, env={"K": "secret"}, transports={"p": fake})
    for _ in range(20):
        asyncio.run(router.complete("r", MSG))
    got, defect = f"accepted; {len(fake.calls)} calls of 1M tokens on a $0.01 cap; warnings {router.warnings}", not router.warnings
except ValueError as e:
    got, defect = f"refused: {e}", False
finish("refused, or a warning that the cap does not limit the model", got, defect)
