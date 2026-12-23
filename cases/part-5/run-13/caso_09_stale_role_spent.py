"""Result.role_spent reports the spending of a window that has already ended."""
import asyncio, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import KeyPool, ModelSpec, Response, RoleBudget, Router, TransportError, Usage

now = [0.0]
async def transport(spec, key, messages, room):
    if spec.key == "a":
        return Response("half an answer", Usage(input=10, output=500), finish="length")
    now[0] = 500.0   # b takes long and fails: the 100 s window ends meanwhile
    raise TransportError("down", status=400)

async def main():
    budget = RoleBudget(1.0, 100, clock=lambda: now[0])
    router = Router(models={k: ModelSpec(k, "p", k, 1.0, 1.0) for k in ("a", "b")}, chains={"r": ["a", "b"]},
                    budgets={"r": budget}, pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": transport})
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    reported = res.role_spent
    budget.resets_in()          # any look at the budget rolls the window
    print(f"expected: role_spent = spending in the current window = ${budget.spent:.6f}")
    print(f"got: role_spent = ${reported:.6f} (the window that ended at t=100; now t=500)")
    return 0 if reported == budget.spent else 1

sys.exit(asyncio.run(main()))
