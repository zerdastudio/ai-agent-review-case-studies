"""A model whose breaker opens while the request waits for a key is called all the same."""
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
    calls = []
    async def go():
        a_fails, refill = asyncio.Event(), asyncio.Event()
        async def transport(spec, key, messages, room):
            calls.append(spec.key)
            if spec.key == "b":
                return Response("B")
            await a_fails.wait()
            raise TransportError("a down", status=400)
        async def sleep(seconds):         # the wait for the refill lasts until the test says so
            await refill.wait()
            clock.t += seconds
        pool = KeyPool("p-a", [("K", "s-a")], rpm=10, max_wait=10, clock=clock, sleep=sleep)
        pool.credentials[0].requests_minute.take(9)          # one request left in the bucket
        router = make(transport, ("a", "b"), clock, pools={"a": pool})
        first = asyncio.create_task(router.complete("r", MSG))    # in flight on a, with the last request
        await asyncio.sleep(0.01)
        second = asyncio.create_task(router.complete("r", MSG))   # waits for a key of a
        await asyncio.sleep(0.01)
        a_fails.set()
        await first                                                # a failed: its breaker (threshold 1) opens
        state = router.breaker.peek("a")
        refill.set()
        result = await second
        return state, [(x.key, x.outcome) for x in result.attempts]
    state, second = asyncio.run(go())
    return verdict("a's breaker is open (None) before the second request sends anything: a is skipped, only b called",
                   f"breaker.peek('a') = {state!r}; second request's attempts {second}; calls {calls}",
                   state is None and calls.count("a") == 1)


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
