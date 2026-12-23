"""Anthropic's stop_reason model_context_window_exceeded (a text cut short) is served and recorded as ok."""
import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.dont_write_bytecode = True
import llm_router
from llm_router import *
logging.disable(logging.CRITICAL)
MSG = [{"role": "user", "content": "hello"}]
OK = Usage(input=1000, output=100)


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def router_of(transport, chain, clock, *, cap=10.0, window=3600.0, on_attempt=None, max_chain=5, threshold=3):
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "secret-" + k)], clock=clock, sleep=clock.sleep)
                         for k in chain},
                  transports={"p-" + k: transport for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def finish(expected, got, bad):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if bad else "no defect")
    return 1 if bad else 0


from types import SimpleNamespace as NS


def main(folder):
    async def create(**kw):
        return NS(content=[NS(type="text", text="The answer is")], stop_reason="model_context_window_exceeded",
                  usage={"input_tokens": 1000, "output_tokens": 100})

    clock = Clock()
    fake = FakeTransport({"b": [Response("a whole answer", OK)]})
    router = router_of(fake, ("a", "b"), clock)
    router.transports["p-a"] = AnthropicTransport(client_factory=lambda key: NS(messages=NS(create=create)))
    r = asyncio.run(router.complete("r", MSG))
    got = [(a.key, a.outcome) for a in r.attempts]
    return finish("[('a', 'truncated'), ('b', 'ok')]", f"{got}; text {r.text!r}, truncated={r.truncated}",
                  got[0] != ("a", "truncated"))


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
