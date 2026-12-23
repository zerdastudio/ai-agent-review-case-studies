"""A Retry-After sent as an HTTP date is ignored: the key is used again long before it."""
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


from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from types import SimpleNamespace as NS


class RateLimited(Exception):
    status_code = 429
    def __init__(self):
        super().__init__("rate limited")
        when = datetime.now(timezone.utc) + timedelta(seconds=600)
        self.response = NS(headers={"retry-after": format_datetime(when, usegmt=True)})


def main(folder):
    calls = []

    async def create(**kw):
        calls.append(clock.t)
        raise RateLimited()

    clock = Clock()
    transport = OpenAICompatTransport(client_factory=lambda key, url: NS(chat=NS(completions=NS(create=create))))
    router = router_of(transport, ("a",), clock)

    async def go():
        for wait in (0, 31):
            clock.t += wait
            try:
                await router.complete("r", MSG)
            except ChainExhausted:
                pass
    asyncio.run(go())
    cred = router.pools["p-a"].credentials[0]
    return finish("1 call: the provider asked for 600 s of rest (as an HTTP date), the second request is 31 s later",
                  f"{len(calls)} calls, at t={calls}; first rest was 30 s", len(calls) != 1)


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        code = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    sys.exit(code)
