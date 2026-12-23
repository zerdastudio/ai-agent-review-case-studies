"""A model skipped because no key of its provider is free still takes a place in max_chain,
so a later model that could serve the request is never called."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import FakeTransport, Response, Usage, ChainExhausted
from llm_router.base import ModelSpec
from llm_router.budget import RoleBudget
from llm_router.limits import KeyPool, CircuitBreaker
from llm_router.router import Router

tmp = tempfile.mkdtemp()
try:
    now = [0.0]
    clock = lambda: now[0]
    ok = lambda t: Response(text=t, usage=Usage(input=1, output=1), finish="stop")
    ft = FakeTransport({"a": [ok("A")], "b": [ok("B"), ok("B")]})
    models = {"a": ModelSpec("a", "pa", "a-model", 1.0, 1.0, max_output_tokens=10),
              "b": ModelSpec("b", "pb", "b-model", 1.0, 1.0, max_output_tokens=10)}
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10.0, clock=clock)},
                    pools={"pa": KeyPool("pa", [("KA", "ka")], rpm=1, max_wait=0, clock=clock),
                           "pb": KeyPool("pb", [("KB", "kb")], max_wait=0, clock=clock)},
                    transports={"pa": ft, "pb": ft}, max_chain=1,
                    breaker=CircuitBreaker(clock=clock), clock=clock)
    msg = [{"role": "user", "content": "hi"}]
    first = asyncio.run(router.complete("r", msg))          # uses a's only request this minute
    print("first request served by", first.key)
    print("expected: second request skips 'a' (no key free) and is served by 'b' "
          "(README: 'At most max_chain models are called; one skipped on the way takes no place')")
    try:
        second = asyncio.run(router.complete("r", msg))
        got = f"served by {second.key}, attempts {[(x.key, x.outcome) for x in second.attempts]}"
        bad = second.key != "b"
    except ChainExhausted as e:
        got = f"ChainExhausted, attempts {[(x.key, x.outcome) for x in e.attempts]}; transport calls {ft.calls}"
        bad = True
    print("got:", got)
    sys.exit(1 if bad else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
