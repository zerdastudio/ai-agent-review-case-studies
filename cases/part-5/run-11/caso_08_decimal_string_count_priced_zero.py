"""A count written as the string '1000.0' passes for a number, then is read as 0, with no warning."""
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
    logged = []
    class Keep(logging.Handler):
        def emit(self, record): logged.append(record.getMessage())
    logging.getLogger("llm_router").addHandler(Keep())
    async def create(**kw):
        return NS(choices=[NS(message=NS(content="hi", refusal=None), finish_reason="stop")],
                  usage={"prompt_tokens": "1000.0", "completion_tokens": "100.0", "total_tokens": "1100.0"})
    router = make(OpenAICompatTransport(client_factory=lambda k, u: NS(chat=NS(completions=NS(create=create)))),
                  ("a",), clock)
    r = asyncio.run(router.complete("r", MSG))
    return verdict("cost $0.002 (1000 in, 100 out), or cost 0 with a 'response without usage' warning",
                   f"cost ${r.request_cost}, usage {r.usage}, warnings {logged}",
                   abs(r.request_cost - 0.002) < 1e-9 or any("without usage" in m for m in logged))


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
