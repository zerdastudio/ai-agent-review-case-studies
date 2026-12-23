"""A model open at the start, whose cooldown ends during the request, is never tried."""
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
    calls = []
    async def t(spec, key, messages, room):
        calls.append(spec.key)
        if spec.key == "a":
            clock.t += 20                            # a slow failure: b's cooldown ends meanwhile
            raise TransportError("boom", status=400)
        return Response("from b", Usage(10, 0, 0, 10))
    r = router(t, ["a", "b"], clock)
    for _ in range(3):
        r.breaker.failure("b")
    clock.t += 50                                    # 10 s of b's 60 s cooldown are left
    try:
        got = asyncio.run(r.complete("r", MSG)).text
    except ChainExhausted as e:
        got = f"ChainExhausted: {e}; calls {calls}; breaker.peek('b') now = {r.breaker.peek('b')!r}"
    return verdict("'from b' (its breaker, read just before the call, gives it its trial)", got, got != "from b")


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
