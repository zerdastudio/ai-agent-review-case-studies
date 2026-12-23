"""With an injected clock, the wait for a refill can spin for ever on a rounding remainder."""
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
    class Stuck(Exception): pass
    clock = Clock()                       # starts at 1000.0, moved only by the pool's own sleeps
    sleeps = []
    async def sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) > 5000:            # without this the case would never end
            raise Stuck
        clock.t += seconds
    pool = KeyPool("p", [("K", "s")], rpm=7, max_wait=10, clock=clock, sleep=sleep)
    async def go():
        for _ in range(7):
            await pool.acquire(1)
        return await pool.acquire(1)      # the next refill is 8.6 s away, within max_wait
    try:
        got = "a key" if asyncio.run(go()) else "None"
    except Stuck:
        got = "still waiting"
    return verdict("a key after one or two sleeps (8.57 s in all)",
                   f"{got} after {len(sleeps)} sleeps; the first {sleeps[0]:.2f} s, the last {sleeps[-1]:.1e} s", got == "a key")


if __name__ == "__main__":
    tmp = tempfile.mkdtemp()
    try:
        code = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(code)
