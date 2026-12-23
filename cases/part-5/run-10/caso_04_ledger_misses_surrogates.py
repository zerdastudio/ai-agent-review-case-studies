"""JsonlLedger loses the row of an attempt whose error holds a lone surrogate"""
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


from llm_router import JsonlLedger

clock = Clock()
path = os.path.join(TMP, "attempts.jsonl")
fake = FakeTransport({"a": [TransportError("bad reply: \ud83d", status=400)], "b": [Response("B", Usage(10, output=5))]})
router = build({"r": ["a", "b"]}, {"a": fake, "b": fake}, clock, on_attempt=JsonlLedger(path))
result = asyncio.run(router.complete("r", MSG))
import json
with open(path, encoding="utf-8") as f:
    rows = [(json.loads(line)["key"], json.loads(line)["outcome"]) for line in f if line.strip()]
made = [(a.key, a.outcome) for a in result.attempts]
finish(f"ledger rows {made}", f"ledger rows {rows}", rows != made)
