"""A model open when the request starts is never read again, though its cooldown ends before its turn."""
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
    async def transport(spec, key, messages, room):
        calls.append(spec.key)
        if spec.key == "a":
            clock.t += 30                 # a slow failure: m's cooldown ends meanwhile
            raise TransportError("a down", status=400)
        return Response("M")
    router = make(transport, ("a", "m"), clock)
    router.breaker.failure("m")           # threshold 1: m opens, for 60 s
    clock.t += 40                         # 20 s left when the request starts
    try:
        got = asyncio.run(router.complete("r", MSG)).key
    except ChainExhausted as e:
        got = f"ChainExhausted: {e}"
    return verdict("a fails after 30 s; m's cooldown is over by then, so m gets its trial and answers",
                   f"{got!r}; calls {calls}; breaker.peek('m') now = {router.breaker.peek('m')!r}", got == "m")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
