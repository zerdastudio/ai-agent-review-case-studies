"""Result.role_spent reports the spending of a window that has already ended."""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import (KeyPool, ModelSpec, Response, RoleBudget, Router, TransportError, Usage)

async def main() -> int:
    now = [0.0]
    clock = lambda: now[0]
    async def a(spec, key, messages, room):
        return Response("cut", Usage(input=1000, output=100), finish="length")
    async def b(spec, key, messages, room):
        now[0] += 200                       # longer than the 100 s window
        raise TransportError("down", status=400)
    models = {k: ModelSpec(k, k, k, input_per_m=1.0, output_per_m=10.0) for k in ("a", "b")}
    budget = RoleBudget(1.0, 100, clock=clock)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": budget},
                    pools={k: KeyPool(k, [(k, "s-" + k)], clock=clock) for k in models},
                    transports={"a": a, "b": b}, clock=clock)
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    budget.is_open()                        # makes the budget look at the clock
    print("expected: role_spent = spending in the current window after this request =", budget.spent)
    print("got: role_spent =", res.role_spent)
    return 1 if res.role_spent != budget.spent else 0

sys.exit(asyncio.run(main()))
