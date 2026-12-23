"""A retry-after written as an HTTP date is dropped, and the key rests the default 30 s."""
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
    from email.utils import formatdate
    import time
    clock = Clock()
    class RateLimited(Exception):
        status_code = 429
        response = NS(headers={"retry-after": formatdate(time.time() + 600, usegmt=True)})
    async def create(**kw):
        raise RateLimited("slow down")
    router = make(OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create)))),
                  ("a", "b"), clock)
    router.transports["p-b"] = FakeTransport({"b": [Response("B")]})
    asyncio.run(router.complete("r", MSG))
    rest = router.pools["p-a"].credentials[0].cooldown_until - clock.t
    return verdict("the key rests about 600 s, as the provider's retry-after says", f"the key rests {rest:.0f} s", rest > 500)


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
