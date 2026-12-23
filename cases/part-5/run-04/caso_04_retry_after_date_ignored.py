"""A Retry-After given as an HTTP date is ignored: the key goes back after 30 s."""
import asyncio, logging, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import llm_router
from llm_router import *
from types import SimpleNamespace as NS

TMP = tempfile.mkdtemp()
logging.getLogger("llm_router").addHandler(logging.NullHandler())


class Clock:
    t = 1000.0
    def __call__(self): return self.t
    async def sleep(self, s): self.t += s


def router(transport, chain, clock, window=3600.0, cap=10.0, **kw):
    """One provider and one key per model, $1 / $10 per million tokens."""
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    kw.setdefault("breaker", CircuitBreaker(3, 60, clock=clock))
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(cap, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=clock.sleep) for k in chain},
                  transports={"p-" + k: transport for k in chain}, clock=clock, **kw)


MSG = [{"role": "user", "content": "hello"}]


def verdict(expected, got, defect):
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    return 1 if defect else 0


def main():
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime
    clock = Clock()
    when = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=600), usegmt=True)
    class RateLimitError(Exception):
        status_code = 429
        response = NS(headers={"retry-after": when})
    sent = []
    async def create(**kw):
        sent.append(clock.t)
        raise RateLimitError("slow down")
    client = NS(chat=NS(completions=NS(create=create)))
    r = router(OpenAICompatTransport(client_factory=lambda k, u: client), ["a"], clock)
    try:
        asyncio.run(r.complete("r", MSG))
    except ChainExhausted:
        pass
    rest = r.pools["p-a"].credentials[0].cooldown_until - clock.t
    return verdict(f"the key rests about 600 s (retry-after: {when})", f"the key rests {rest:.0f} s", rest < 500)


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
