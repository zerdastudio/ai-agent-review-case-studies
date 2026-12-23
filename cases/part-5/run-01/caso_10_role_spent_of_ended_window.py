import sys, os, asyncio
sys.path.insert(0, os.path.abspath("src"))
from llm_router import Router, ModelSpec, KeyPool, RoleBudget, Response, TransportError, Usage

async def main():
    now = [0.0]
    async def transport(spec, key, messages, room):
        if spec.key == "a":
            return Response("cut short", Usage(input=10), finish="length")        # $0.00001
        now[0] = 150.0                       # 'b' fails after the 100s window has ended
        raise TransportError("HTTP 500", status=500)
    budget = RoleBudget(10, 100, clock=lambda: now[0])
    router = Router(models={k: ModelSpec(k, "p", k, 1.0, 1.0) for k in "ab"}, chains={"r": ["a", "b"]},
                    budgets={"r": budget}, pools={"p": KeyPool("p", [("K", "s")], clock=lambda: now[0])},
                    transports={"p": transport}, clock=lambda: now[0])
    r = await router.complete("r", [{"role": "user", "content": "hi"}])
    reported = r.role_spent
    budget.resets_in()                       # any look at the window rolls it
    print("expected: role_spent is the spending of the current window: 0 (the cost was in the ended one)")
    print(f"got: role_spent={reported}  (the budget itself, once looked at, says {budget.spent})")
    return 1 if reported != budget.spent else 0

sys.exit(asyncio.run(main()))
