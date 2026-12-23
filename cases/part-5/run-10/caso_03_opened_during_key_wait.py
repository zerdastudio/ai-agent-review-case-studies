"""a model that opens while the request waits for a key is called all the same"""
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


async def main():
    waiting, go = asyncio.Event(), asyncio.Event()
    calls = []

    async def slow_sleep(seconds):       # the wait for a refill: other requests run meanwhile
        waiting.set()
        await go.wait()
        clock.t += seconds

    first_gate = asyncio.Event()

    async def m(spec, key, messages, room):
        calls.append(router.breaker.peek("m"))
        if len(calls) == 1:
            await first_gate.wait()
        raise TransportError("m down", status=400)

    async def b(spec, key, messages, room):
        return Response("B", Usage(10, output=5))

    pool = KeyPool("p-m", [("k", "s")], rpm=60, max_wait=10, clock=clock, sleep=slow_sleep)
    router = build({"r": ["m", "b"]}, {"m": m, "b": b}, clock, pools={"p-m": pool})
    pool.credentials[0].requests_minute.take(59)             # one request left now, the next in 1 s
    first = asyncio.create_task(router.complete("r", MSG))   # in flight on m
    await asyncio.sleep(0.01)
    second = asyncio.create_task(router.complete("r", MSG))  # m is closed: waits for its key
    await waiting.wait()
    first_gate.set()
    await first                                              # m failed: its breaker (threshold 1) is open
    go.set()
    await second
    return calls

calls = asyncio.run(main())
finish("m called once: its breaker is open when the second request gets its key",
       f"m called {len(calls)} times; breaker (None = open) at each call: {calls}",
       len(calls) == 2 and calls[1] is None)
