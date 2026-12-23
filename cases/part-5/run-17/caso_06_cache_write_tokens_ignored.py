"""Cache-write tokens of an OpenAI-compatible reply are priced as plain input."""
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
    from dataclasses import replace
    clock = Clock()

    class Client:
        def __init__(self):
            self.chat = NS(completions=self)
        async def create(self, **kw):       # the usage block OpenRouter sends for a prompt written to the cache
            return NS(choices=[NS(message=NS(content="done", refusal=None), finish_reason="stop")],
                      usage={"prompt_tokens": 10000, "completion_tokens": 10, "total_tokens": 10010,
                             "prompt_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 9000}})

    router = build(OpenAICompatTransport(client_factory=lambda key, url: Client()), clock, ["a"])
    router.models["a"] = replace(router.models["a"], cache_write_per_m=1.25)
    r = asyncio.run(router.complete("r", MSG))
    want = (1000 * 1.0 + 9000 * 1.25 + 10 * 10.0) / 1e6
    return f"cache_write=9000, cost ${want:.6f}", f"{r.usage}, cost ${r.request_cost:.6f}", \
        abs(r.request_cost - want) > 1e-9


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
