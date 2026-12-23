"""an OpenAI answer stopped by the content filter is served as a complete one"""
import asyncio, logging, os, shutil, sys, tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import (ChainExhausted, CircuitBreaker, FakeTransport, KeyPool, ModelSpec, Response, RoleBudget,
                        Router, TransportError, Usage)

logging.disable(logging.CRITICAL)
MSG = [{"role": "user", "content": "hello"}]
TMP = tempfile.mkdtemp()


class Clock:
    t = 1000.0

    def __call__(self):
        return self.t

    async def sleep(self, seconds):
        self.t += seconds


def build(chains, transports, clock, *, threshold=1, max_chain=5, window=None, on_attempt=None, pools=None):
    keys = list(dict.fromkeys(k for c in chains.values() for k in c))
    models = {k: ModelSpec(k, "p-" + k, "model-" + k, input_per_m=1.0, output_per_m=10.0) for k in keys}
    all_pools = {"p-" + k: KeyPool("p-" + k, [("key-" + k, "secret-" + k)], clock=clock, sleep=clock.sleep)
                 for k in keys}
    all_pools.update(pools or {})
    return Router(models=models, chains=chains, budgets={r: RoleBudget(100.0, window, clock=clock) for r in chains},
                  pools=all_pools, transports={"p-" + k: transports[k] for k in keys}, max_chain=max_chain,
                  breaker=CircuitBreaker(threshold, 60, clock=clock), on_attempt=on_attempt, clock=clock)


def finish(expected, got, defect):
    shutil.rmtree(TMP, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    sys.exit(1 if defect else 0)


from types import SimpleNamespace as NS
from llm_router import OpenAICompatTransport

clock = Clock()


async def create(**kw):          # the stand-in SDK client: the reply of a filtered completion
    return NS(choices=[NS(message=NS(content="The first step is to", refusal=None), finish_reason="content_filter")],
              usage={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15})

a = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
b = FakeTransport({"b": [Response("the whole answer", Usage(10, output=5))]})
result = asyncio.run(build({"r": ["a", "b"]}, {"a": a, "b": b}, clock).complete("r", MSG))
got = (result.key, result.text, "truncated=%s" % result.truncated, [x.outcome for x in result.attempts])
finish("a's cut text is not `ok`: the request moves on to b", got, result.key == "a" and not result.truncated)
