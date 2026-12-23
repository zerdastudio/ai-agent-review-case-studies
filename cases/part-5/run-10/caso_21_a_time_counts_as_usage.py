"""a usage block with null counts and any other number is priced at zero without a warning"""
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

logging.disable(logging.NOTSET)
seen = []
handler = logging.Handler()
handler.emit = lambda record: seen.append(record.getMessage())
logging.getLogger("llm_router").addHandler(handler)
logging.getLogger("llm_router").propagate = False
clock = Clock()


async def create(**kw):
    return NS(choices=[NS(message=NS(content="an answer", refusal=None), finish_reason="stop")],
              usage={"prompt_tokens": None, "completion_tokens": None, "total_time": 0.31, "cost": 0.002})

a = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
result = asyncio.run(build({"r": ["a"]}, {"a": a}, clock).complete("r", MSG))
finish("a warning that the reply has no usage", f"cost ${result.request_cost}, warnings {seen}",
       result.request_cost == 0 and not seen)
