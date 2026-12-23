import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import KeyPool, ModelSpec, Response, RoleBudget, Router, TransportError, Usage

async def main():
    now = [1000.0]
    clock = lambda: now[0]
    async def transport(spec, key, messages, room):
        if spec.key == "a":
            return Response("cut", Usage(input=1000, output=100), finish="length")
        now[0] += 150                      # b outlasts the 100 s window, then fails
        raise TransportError("HTTP 503", status=503)
    models = {k: ModelSpec(k, "p", k, input_per_m=1, output_per_m=10) for k in "ab"}
    budget = RoleBudget(1.0, 100, clock=clock)
    router = Router(models=models, chains={"r": ["a", "b"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "s"), ("K2", "s2")], clock=clock)},
                    transports={"p": transport}, clock=clock)
    res = await router.complete("r", [{"role": "user", "content": "hi"}])
    budget.resets_in()                     # any look at the budget now ends the old window
    print("expected: role_spent = the current window's spending, $0 (a's window ended during b's call)")
    print(f"got: role_spent ${res.role_spent:.6f}; budget right after: spent ${budget.spent:.6f}")
    return res.role_spent != budget.spent

sys.exit(1 if asyncio.run(main()) else 0)
