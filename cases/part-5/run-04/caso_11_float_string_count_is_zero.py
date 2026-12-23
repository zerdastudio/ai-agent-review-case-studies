"""A count written as '1000.0' is taken as a number by the usage check and as zero by the pricing."""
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
    seen = []
    class H(logging.Handler):
        def emit(self, rec): seen.append(rec.getMessage())
    logging.getLogger("llm_router").addHandler(H())
    usage = {"input_tokens": "1000.0", "output_tokens": "100.0"}
    reply = NS(content=[NS(type="text", text="hi")], stop_reason="end_turn", usage=usage)
    async def create(**kw): return reply
    client = NS(messages=NS(create=create))
    r = router(AnthropicTransport(client_factory=lambda k: client), ["a"], clock)
    res = asyncio.run(r.complete("r", MSG))
    return verdict("cost 0.002 (1000 in, 100 out), or zero with a warning",
                   f"cost {res.attempts[0].cost}, usage {res.usage}, warnings {seen}",
                   res.attempts[0].cost == 0 and not seen)


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
