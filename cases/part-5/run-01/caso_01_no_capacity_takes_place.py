import sys, os, asyncio
sys.path.insert(0, os.path.abspath("src"))
from llm_router import Router, ModelSpec, FakeTransport, Response, KeyPool, RoleBudget, ChainExhausted

async def main():
    models = {k: ModelSpec(k, p, k, 1.0, 1.0) for k, p in (("a", "p1"), ("b", "p2"))}
    t = FakeTransport({"a": [Response("A")], "b": [Response("B")]})
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": RoleBudget(10)},
                    pools={"p1": KeyPool("p1", [("K1", "s1")], rpm=1, max_wait=0),
                           "p2": KeyPool("p2", [("K2", "s2")])},
                    transports={"p1": t, "p2": t}, max_chain=1)
    msg = [{"role": "user", "content": "hi"}]
    await router.complete("r", msg)          # uses the only request of p1 this minute
    print("expected: 'a' is skipped (no key free) and takes no place in max_chain=1; 'b' answers")
    try:
        r = await router.complete("r", msg)
        print("got:", r.key, [(a.key, a.outcome) for a in r.attempts]); return 0
    except ChainExhausted as e:
        print("got: ChainExhausted", [(a.key, a.outcome) for a in e.attempts], "calls sent:", t.calls); return 1

sys.exit(asyncio.run(main()))
