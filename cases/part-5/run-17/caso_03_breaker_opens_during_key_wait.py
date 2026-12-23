"""A model whose breaker opens while the request waits for its key is called anyway."""
import asyncio, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from types import SimpleNamespace as NS
from llm_router import *
from llm_router import KeyPool, RoleBudget, CircuitBreaker

MSG = [{"role": "user", "content": "hello"}]


class Clock:
    t = 1000.0
    def __call__(self):
        return self.t
    async def sleep(self, s):
        self.t += s


def build(transport, clock, chain, **kw):
    """One provider and one key per model, everything on the same hand-moved clock."""
    limits = kw.pop("limits", {})
    window = kw.pop("window", 3600)
    sleep = kw.pop("sleep", clock.sleep)
    max_wait = kw.pop("max_wait", 10.0)
    models = {k: ModelSpec(k, "p-" + k, "m-" + k, input_per_m=1.0, output_per_m=10.0) for k in chain}
    return Router(models=models, chains={"r": list(chain)}, budgets={"r": RoleBudget(1.0, window, clock=clock)},
                  pools={"p-" + k: KeyPool("p-" + k, [("K", "s-" + k)], clock=clock, sleep=sleep, max_wait=max_wait,
                                           **limits.get(k, {})) for k in chain},
                  transports={"p-" + k: transport for k in chain},
                  breaker=CircuitBreaker(3, 60, clock=clock), clock=clock, **kw)


def ok(text="fine", **kw):
    return Response(text, Usage(input=1000, output=100), **kw)


def main(folder):
    clock = Clock()
    calls = []

    async def go():
        fail = asyncio.Event()

        async def transport(spec, key, messages, room):
            calls.append(spec.key)
            if spec.key == "a":
                if len(calls) <= 3:
                    await fail.wait()
                raise TransportError("bad", status=400)
            return ok("from b")

        async def sleep(s):                  # while the 4th request waits for a key, the first three fail
            fail.set()
            for _ in range(50):
                await asyncio.sleep(0)
            state.append(router.breaker.peek("a"))
            clock.t += s

        state = []
        router = build(transport, clock, ["a", "b"], limits={"a": {"rpm": 3}}, sleep=sleep, max_wait=30.0)
        first = [asyncio.ensure_future(router.complete("r", MSG)) for _ in range(3)]
        for _ in range(20):
            await asyncio.sleep(0)
        last = await router.complete("r", MSG)
        await asyncio.gather(*first)
        return state, [(a.key, a.outcome) for a in last.attempts]

    state, attempts = asyncio.run(go())
    return "the waiting request skips a (its breaker is open: verdict None) and goes to b only", \
        f"breaker verdict on a during the wait {state}; the request's attempts {attempts}; a called {calls.count('a')} times", \
        state[-1] is None and calls.count("a") > 3


if __name__ == "__main__":
    folder = tempfile.mkdtemp()
    try:
        expected, got, defect = main(folder)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("expected:", expected)
    print("got:     ", got)
    print("DEFECT" if defect else "no defect")
    sys.exit(1 if defect else 0)
