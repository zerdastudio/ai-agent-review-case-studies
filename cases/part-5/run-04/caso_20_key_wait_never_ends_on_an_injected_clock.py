"""With an injected clock, the wait for a key can loop for ever on a rounding remainder."""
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
    class Stuck(Exception):
        pass
    stuck = []
    for rpm in (6, 7, 9, 10, 11, 13, 60):
        clock = Clock()
        sleeps = []
        async def sleep(s):                          # moves the clock by exactly what the pool asks for
            sleeps.append(s)
            clock.t += s
            if len(sleeps) > 1000:
                raise Stuck
        async def go():
            pool = KeyPool("p", [("K", "s")], rpm=rpm, max_wait=60, clock=clock, sleep=sleep)
            for _ in range(rpm * 2):                 # the first `rpm` go at once, each of the others waits a refill
                sleeps.clear()
                await pool.acquire(1)
        try:
            asyncio.run(go())
        except Stuck:
            stuck.append(rpm)
            print(f"rpm={rpm}: 1000 sleeps in one acquire(); the last ones asked for {sleeps[-1]!r} s, "
                  f"and the clock stays at {clock.t!r}")
    return verdict("every acquire() returns after a refill", f"acquire() never returns with rpm in {stuck}", bool(stuck))


try:
    code = main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
sys.exit(code)
