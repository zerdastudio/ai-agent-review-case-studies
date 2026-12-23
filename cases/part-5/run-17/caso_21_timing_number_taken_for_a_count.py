"""Any number in the usage block, such as a duration, makes null counts pass as usage: priced at zero, no warning."""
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
    import logging
    logs = []
    handler = logging.Handler()
    handler.emit = lambda rec: logs.append(rec.getMessage())
    log = logging.getLogger("llm_router")
    log.addHandler(handler)
    log.propagate = False

    class Client:
        def __init__(self):
            self.chat = NS(completions=self)
        async def create(self, **kw):       # every count is null; the only number is a duration in seconds
            return NS(choices=[NS(message=NS(content="done", refusal=None), finish_reason="stop")],
                      usage={"prompt_tokens": None, "completion_tokens": None, "total_tokens": None,
                             "total_time": 0.41})

    transport = OpenAICompatTransport(client_factory=lambda key, url: Client())
    router = build(transport, Clock(), ["a"])
    result = asyncio.run(router.complete("r", MSG))
    usage = asyncio.run(transport(router.models["a"], "key", MSG, 10)).usage
    return "Response.usage is None, and a 'response without usage' warning", \
        f"Response.usage = {usage}; cost ${result.request_cost:.6f}; warnings {logs}", \
        usage is not None and result.request_cost == 0 and not logs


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
