"""build_router/load_router take `clock=` (passed on to Router) but build the breaker, the budgets and the key
buckets on the real clock: under the clock the caller gave, a model whose cooldown is over stays out."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import FakeTransport, Response, Usage, TransportError, load_router

tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "router.toml")
    with open(path, "w") as f:
        f.write("""
[router]
budget_usd = 10.0
breaker_threshold = 1
breaker_cooldown = 60

[providers.p]
api_key_env = ["K"]

[models.a]
provider = "p"
input_per_m = 1.0
output_per_m = 1.0
max_output_tokens = 10

[models.b]
provider = "p"
input_per_m = 1.0
output_per_m = 1.0
max_output_tokens = 10

[roles.r]
chain = ["a", "b"]
""")
    now = [1000.0]
    clock = lambda: now[0]
    ok = lambda t: Response(text=t, usage=Usage(input=1, output=1), finish="stop")
    ft = FakeTransport({"a": [TransportError("boom", status=400), ok("A")], "b": [ok("B"), ok("B")]})
    router = load_router(path, env={"K": "secret"}, transports={"p": ft}, clock=clock)
    msg = [{"role": "user", "content": "hi"}]
    first = asyncio.run(router.complete("r", msg))     # a fails (breaker opens, threshold 1), b answers
    print("first:", [(x.key, x.outcome) for x in first.attempts])
    now[0] += 3600                                     # an hour later on the router's clock: cooldown (60s) is over
    second = asyncio.run(router.complete("r", msg))
    got = [(x.key, x.outcome) for x in second.attempts]
    print("expected: after the cooldown on the given clock, 'a' gets its trial and answers: [('a', 'ok')]")
    print("  (README, Design choices: 'Everything with a clock takes the clock as a parameter')")
    print("got:", got, "| breaker:", router.breaker.snapshot())
    sys.exit(0 if got and got[0] == ("a", "ok") else 1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
