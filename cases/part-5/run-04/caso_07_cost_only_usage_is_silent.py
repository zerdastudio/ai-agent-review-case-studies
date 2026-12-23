"""A usage block with null counts and only a cost is priced at zero without a warning."""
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
    usage = {"prompt_tokens": None, "completion_tokens": None, "total_tokens": None, "cost": 0.25}
    reply = NS(choices=[NS(message=NS(content="hi", refusal=None), finish_reason="stop")], usage=usage)
    async def create(**kw): return reply
    client = NS(chat=NS(completions=NS(create=create)))
    r = router(OpenAICompatTransport(client_factory=lambda k, u: client), ["a"], clock)   # use_reported_cost off
    res = asyncio.run(r.complete("r", MSG))
    return verdict("no count in the block: priced at zero WITH a warning",
                   f"cost {res.attempts[0].cost}, warnings {seen}", res.attempts[0].cost == 0 and not seen)


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
