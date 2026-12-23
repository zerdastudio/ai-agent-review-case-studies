"""An OpenAI text stopped halfway by the content filter is returned as a full answer."""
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
    async def create(**kw):
        if kw["model"] == "m-a":
            return NS(choices=[NS(message=NS(content="The first step is to", refusal=None),
                                  finish_reason="content_filter")],
                      usage={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15})
        return NS(choices=[NS(message=NS(content="A whole answer.", refusal=None), finish_reason="stop")],
                  usage={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15})
    client = NS(chat=NS(completions=NS(create=create)))
    r = router(OpenAICompatTransport(client_factory=lambda k, u: client), ["a", "b"], clock)
    res = asyncio.run(r.complete("r", MSG))
    return verdict("'A whole answer.' from b (a's text was cut short, and another model remains)",
                   f"{res.text!r} from {res.key}, truncated={res.truncated}, outcomes "
                   f"{[(a.key, a.outcome) for a in res.attempts]}", res.key == "a" and not res.truncated)


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
