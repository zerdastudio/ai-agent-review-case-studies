"""Visible output is lost when an endpoint reports reasoning in the details but outside completion_tokens."""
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
    # prompt 1000 + completion 100 + reasoning 300 = total 1400: the total says thinking is NOT inside completion
    usage = {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1400,
             "completion_tokens_details": {"reasoning_tokens": 300}}
    reply = NS(choices=[NS(message=NS(content="hi", refusal=None), finish_reason="stop")], usage=usage)
    async def create(**kw): return reply
    client = NS(chat=NS(completions=NS(create=create)))
    r = router(OpenAICompatTransport(client_factory=lambda k, u: client), ["a"], clock)
    res = asyncio.run(r.complete("r", MSG))
    want = (1000 * 1 + 400 * 10) / 1e6
    return verdict(f"1400 tokens, output 100 + reasoning 300, cost {want:.6f}",
                   f"{res.usage.total} tokens, output {res.usage.output} + reasoning {res.usage.reasoning}, "
                   f"cost {res.attempts[0].cost:.6f}", abs(res.attempts[0].cost - want) > 1e-9)


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
