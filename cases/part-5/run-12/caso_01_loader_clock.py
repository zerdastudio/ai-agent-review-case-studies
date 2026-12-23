"""build_router(..., clock=fake): the router takes the clock, but the breaker it builds keeps time.monotonic."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import FakeTransport
from llm_router.config import build_router
from llm_router.base import Response, Usage, TransportError

tmp = tempfile.mkdtemp()
try:
    now = [1000.0]
    clock = lambda: now[0]
    conf = {"router": {"budget_usd": 10.0, "breaker_threshold": 1, "breaker_cooldown": 60},
            "providers": {"p": {"api_key_env": ["K"]}},
            "models": {"m": {"provider": "p", "input_per_m": 1.0, "output_per_m": 1.0}},
            "roles": {"r": {"chain": ["m"]}}}
    t = FakeTransport({"m": [TransportError("boom", status=400),
                             Response(text="hi", usage=Usage(input=1, output=1))]})
    r = build_router(conf, env={"K": "x"}, transports={"p": t}, clock=clock)
    async def go():
        try:
            await r.complete("r", [{"role": "user", "content": "q"}])
        except Exception:
            pass
        now[0] += 3600   # an hour later on the clock given: the 60 s cooldown is over
        return r.breaker.peek("m")
    got = asyncio.run(go())
    print("expected: breaker.peek('m') == 'probe' one hour later on the injected clock")
    print("got:     ", repr(got), "| breaker clock is the injected one:", r.breaker._clock is clock)
    sys.exit(0 if got == "probe" else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
