import sys, os, asyncio
sys.path.insert(0, os.path.abspath("src"))
from llm_router import Router, ModelSpec, KeyPool, RoleBudget, FakeTransport, Response, Usage

async def main():
    rows = []
    # a custom transport passes on a provider's null count
    t = FakeTransport({"a": [Response("A", Usage(input=10, output=None))], "b": [Response("B")]})
    router = Router(models={k: ModelSpec(k, "p", k, 1.0, 1.0) for k in "ab"}, chains={"r": ["a", "b"]},
                    budgets={"r": RoleBudget(10)}, pools={"p": KeyPool("p", [("K", "s")])},
                    transports={"p": t}, on_attempt=rows.append)
    print("expected: the call to 'a' is in the ledger (answered, or a failure with 'b' tried)")
    try:
        r = await router.complete("r", [{"role": "user", "content": "hi"}])
        print("got:", r.key, [(a.key, a.outcome) for a in rows]); code = 0
    except TypeError as e:
        print("got: TypeError:", e, "| ledger rows:", rows, "| calls sent:", t.calls); code = 1
    return code

sys.exit(asyncio.run(main()))
