"""A model whose breaker opens while the request waits for a key is called all the same."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import llm_router
from llm_router import *
from types import SimpleNamespace as NS

TMP = tempfile.mkdtemp()
logging.getLogger("llm_router").addHandler(logging.NullHandler())


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def router(transport, chain, clock, window=3600.0, cap=10.0, **kw):
    """One provider and one key per model, $1 / $10 per million tokens."""
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    kw.setdefault("breaker", CircuitBreaker(3, 60, clock=clock))
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=clock.sleep) for k in chain},
                  transports={"p-" + k: transport for k in chain}, clock=clock, **kw)


MSG = [{"role": "user", "content": "hello"}]


def verdict(expected, got, defect):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    return 1 if defect else 0


def main():
    clock = Clock()
    t = FakeTransport({"a": [Response("from a", Usage(10, 0, 0, 10))], "b": [Response("from b", Usage(10, 0, 0, 10))]})
    r = router(t, ["a", "b"], clock)
    async def sleep(s):                              # during the 1 s wait, other requests on a fail three times
        clock.t += s
        for _ in range(3):
            r.breaker.failure("a", 0)
    pool = r.pools["p-a"] = KeyPool("p-a", [("K", "s")], rpm=60, clock=clock, sleep=sleep)
    pool.credentials[0].take(1)
    pool.credentials[0].requests_minute.take(59)     # no request left: one comes back in 1 s
    seen = []
    async def spy(spec, key, messages, room):
        seen.append((spec.key, r.breaker.peek(spec.key)))
        return await t(spec, key, messages, room)
    r.transports = {k: spy for k in r.transports}
    asyncio.run(r.complete("r", MSG))
    return verdict("a is open when its call is due: skipped, b called", f"(model called, its breaker then): {seen}",
                   seen[0] == ("a", None))


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
