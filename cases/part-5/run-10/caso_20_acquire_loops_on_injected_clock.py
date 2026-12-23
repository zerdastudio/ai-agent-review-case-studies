"""KeyPool.acquire loops for ever on an injected clock, over a rounding remainder"""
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


class Endless(Exception):
    pass


def try_rpm(rpm):
    clock = Clock()
    waits = []

    async def sleep(seconds):            # sleeps exactly as long as asked
        clock.t += seconds
        waits.append(seconds)
        if len(waits) > 5000:
            raise Endless

    async def go():
        pool = KeyPool("p", [("k", "s")], rpm=rpm, max_wait=100, clock=clock, sleep=sleep)
        for _ in range(rpm + 3):         # the last three wait for a refill each
            assert await pool.acquire(1) is not None
    try:
        asyncio.run(go())
    except Endless:
        return waits[-1]
    return None

stuck = {rpm: last for rpm in range(1, 100) if (last := try_rpm(rpm)) is not None}
example = next(iter(stuck.items()), None)
finish("every acquire ends after about one wait", f"{len(stuck)} of 99 rpm values never end (stopped after 5000 waits); "
       f"first (rpm, last wait in s): {example}", bool(stuck))
