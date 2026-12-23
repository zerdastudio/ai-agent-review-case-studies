"""A generation the provider ended with an error (finish_reason 'error') is returned as a complete answer."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
import llm_router
from llm_router import *
from llm_router import CircuitBreaker, KeyPool, RoleBudget
logging.getLogger("llm_router").addHandler(logging.NullHandler())
MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def verdict(expected, got, good):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if not good else "no defect")
    return 0 if good else 1


def make(transport, chain, clock, cap=10.0, window=None, max_chain=5, threshold=1, pools=None, on_attempt=None, **spec):
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, **{"input_per_m": 1.0, "output_per_m": 10.0, **spec.get(k, {})})
              for k in chain}
    pools = pools or {}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: pools.get(k) or KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=clock.sleep)
                         for k in chain},
                  transports={"p-" + k: transport for k in chain}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def main(tmp):
    clock = Clock()
    async def create(**kw):               # HTTP 200, but the upstream model broke off: text cut in the middle
        return NS(choices=[NS(message=NS(content="The three causes are: fir", refusal=None), finish_reason="error",
                              error={"code": 502, "message": "upstream error"})],
                  usage={"prompt_tokens": 10, "completion_tokens": 7, "total_tokens": 17})
    t = OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create))))
    router = make(t, ("a", "b"), clock)
    router.transports["p-b"] = FakeTransport({"b": [Response("the whole answer")]})
    r = asyncio.run(router.complete("r", MSG))
    return verdict("a's broken generation is not 'ok'; b is called and gives the whole answer",
                   f"key {r.key!r}, truncated={r.truncated}, text {r.text!r}, outcomes {[x.outcome for x in r.attempts]}",
                   r.key == "b")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
