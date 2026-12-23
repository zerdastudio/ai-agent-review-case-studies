"""a model that recovers while the request is on an earlier one is never tried"""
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
    x_gate, m_gate = asyncio.Event(), asyncio.Event()
    calls = []

    async def x(spec, key, messages, room):
        await x_gate.wait()
        raise TransportError("x down", status=400)

    async def m(spec, key, messages, room):
        calls.append("m")
        await m_gate.wait()
        return Response("M", Usage(10, output=5))

    router = build({"r": ["x", "m"], "s": ["m"]}, {"x": x, "m": m}, clock)
    router.breaker.failure("m")
    clock.t += 60                                            # m may take its one trial
    trial = asyncio.create_task(router.complete("s", MSG))   # another request takes it
    await asyncio.sleep(0.01)
    r = asyncio.create_task(router.complete("r", MSG))       # starts while m is on trial, waits on x
    await asyncio.sleep(0.01)
    m_gate.set()
    await trial                                              # m answered: its breaker is closed
    state = router.breaker.peek("m")
    x_gate.set()                                             # only now does x fail
    try:
        return state, "answer from " + (await r).key
    except ChainExhausted as e:
        return state, f"ChainExhausted {[(a.key, a.outcome) for a in e.attempts]}"

state, got = asyncio.run(main())
finish("answer from m (its breaker is closed when x fails)", f"{got}; breaker of m: {state}",
       state == "closed" and got != "answer from m")
