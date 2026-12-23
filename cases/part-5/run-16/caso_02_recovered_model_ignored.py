"""A model whose cooldown ends while the request is on an earlier model is never tried."""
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
    clock = Clock()
    calls = []

    async def transport(spec, key, messages, room):
        calls.append(spec.key)
        if spec.key == "a":
            clock.t += 30                       # a slow failure: b's cooldown ends meanwhile
            raise TransportError("a down", status=400)
        return Response("B", OK)

    router = router_of(transport, ("a", "b"), clock)
    for _ in range(3):
        router.breaker.failure("b")             # b opens at t=1000, its cooldown (60 s) ends at t=1060
    clock.t += 40
    try:
        got = "answer from " + asyncio.run(router.complete("r", MSG)).key
    except ChainExhausted as e:
        got = f"ChainExhausted: {e}"
    return finish("answer from b (when a fails, the breaker gives b its trial)",
                  f"{got}; calls: {calls}; breaker.peek('b') now: {router.breaker.peek('b')!r}",
                  got != "answer from b")


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
