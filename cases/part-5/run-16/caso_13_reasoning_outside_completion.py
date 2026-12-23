"""Reasoning reported in the details but outside completion_tokens: the visible output is lost from usage and cost."""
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

# reasoning named in the details, but left out of completion_tokens: only the total holds everything
USAGE = {"prompt_tokens": 32, "completion_tokens": 9, "total_tokens": 135,
         "completion_tokens_details": {"reasoning_tokens": 94}}


def main(folder):
    async def create(**kw):
        return NS(choices=[NS(message=NS(content="hi", refusal=None), finish_reason="stop")], usage=dict(USAGE))

    seen = []
    t = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
    router = router_of(t, ("a",), Clock(), on_attempt=seen.append)
    asyncio.run(router.complete("r", MSG))
    u, cost = seen[0].usage, seen[0].cost
    right = (32 * 1.0 + (9 + 94) * 10.0) / 1e6
    return finish(f"output 9, reasoning 94, {USAGE['total_tokens']} tokens in all, cost ${right:.6f}",
                  f"output {u.output}, reasoning {u.reasoning}, {u.total} tokens in all, cost ${cost:.6f}",
                  u.total != USAGE["total_tokens"] or abs(cost - right) > 1e-12)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
