"""A request that was waiting for a key calls the model although its breaker opened during the wait."""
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
    async def go():
        clock = Clock()
        gate, slept = asyncio.Event(), asyncio.Event()
        sent = []

        async def transport(spec, key, messages, room):
            sent.append(spec.key)
            if spec.key == "a":
                await gate.wait()
                raise TransportError("a down", status=400)     # 400: the key does not rest, only the breaker counts
            return Response("B", OK)

        async def sleep(seconds):                              # the wait for a key, on the case's own clock
            await slept.wait()
            clock.t += seconds

        router = router_of(transport, ("a", "b"), clock)       # breaker: 3 failures, 60 s
        router.pools["p-a"] = KeyPool("p-a", [("K", "secret-a")], rpm=30, max_wait=10, clock=clock, sleep=sleep)
        router.pools["p-a"].credentials[0].requests_minute.take(27)            # 3 requests left this minute; a refill every 2 s
        first = [asyncio.create_task(router.complete("r", MSG)) for _ in range(3)]
        await asyncio.sleep(0.01)                              # three calls to a in flight
        late = asyncio.create_task(router.complete("r", MSG))  # the fourth waits for a's key
        await asyncio.sleep(0.01)
        before = sent.count("a")
        gate.set()
        await asyncio.gather(*first)                           # the three fail: a's breaker opens
        verdict = router.breaker.peek("a")
        slept.set()                                            # 2 s later the key has room again
        result = await late
        return before, verdict, sent.count("a"), [(x.key, x.outcome) for x in result.attempts]

    before, verdict, total, attempts = asyncio.run(go())
    if before != 3 or verdict is not None:
        print(f"the case did not set up what it needs: {before} calls, breaker {verdict!r}")
        return 2
    return finish("3 calls to a; the fourth request skips it (its breaker opened before the call was sent): [('b', 'ok')]",
                  f"{total} calls to a; the fourth request: {attempts}", total != 3)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
