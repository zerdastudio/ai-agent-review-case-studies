"""Visible output is dropped when reasoning is reported beside completion_tokens, not inside it."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import *
from llm_router import KeyPool, RoleBudget, CircuitBreaker

MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self):
        return self.t
    async def sleep(self, s):
        self.t += s


def build(transport, clock, chain, **kw):
    """One provider and one key per model, everything on the same hand-moved clock."""
    limits = kw.pop("limits", {})
    window = kw.pop("window", 3600)
    sleep = kw.pop("sleep", clock.sleep)
    max_wait = kw.pop("max_wait", 10.0)
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(1.0, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=sleep, max_wait=max_wait,
                                           **limits.get(k, {})) for k in chain},
                  transports={"p-" + k: transport for k in chain},
                  breaker=CircuitBreaker(3, 60, clock=clock), clock=clock, **kw)


def ok(text="fine", **kw):
    return Response(text, Usage(input=1000, output=100), **kw)


def main(folder):
    clock = Clock()

    class Client:
        def __init__(self):
            self.chat = NS(completions=self)
        async def create(self, **kw):       # 100 + 100 + 800 = 1000: here completion_tokens leaves reasoning out
            return NS(choices=[NS(message=NS(content="done", refusal=None), finish_reason="stop")],
                      usage={"prompt_tokens": 100, "completion_tokens": 100, "total_tokens": 1000,
                             "completion_tokens_details": {"reasoning_tokens": 800}})

    router = build(OpenAICompatTransport(client_factory=lambda key, url: Client()), clock, ["a"])
    r = asyncio.run(router.complete("r", MSG))
    want = (100 * 1.0 + 900 * 10.0) / 1e6
    return f"1000 tokens counted (the reply total), cost ${want:.6f}", \
        f"{r.usage.total} tokens counted, {r.usage}, cost ${r.request_cost:.6f}", r.usage.total < 1000


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        expected, got, defect = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    sys.exit(1 if defect else 0)
