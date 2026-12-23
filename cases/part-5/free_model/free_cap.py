"""A model declared free whose provider reports a real cost of $0.05 a call, on a role with a cap of $0.10.
How many of 100 requests are sent, and how much is spent? Played twice: one request after the other, and one request
followed by 99 sent together.

Usage: python3 free_cap.py <folder of a clone of zerdastudio/llm-router>       (standard library only, no network)

Two forms of the same model: with prices 0 and 0, and with prices $1 and $10 per million tokens written next to it.
On a version whose ModelSpec has no field `free`, the first form is how a free model was written, and the second is
charged at the prices written. Exits 1 if more than $0.15 is spent one after the other: the cap, plus one call it could
not foresee. Sent together, a call with no price written for it holds nothing under the cap: the release says so in its
README.
"""
import asyncio
import logging
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), "src"))
from llm_router import BudgetExhausted, KeyPool, ModelSpec, Response, RoleBudget, Router, Usage  # noqa: E402

logging.disable(logging.CRITICAL)


async def provider(spec, key, messages, max_tokens):
    await asyncio.sleep(0)
    return Response("text", Usage(input=10, output=10), reported_cost=0.05)


def spend(price_in, price_out, together):
    free = {"free": True} if "free" in ModelSpec.__dataclass_fields__ else {}
    model = ModelSpec("m", "p", "m", input_per_m=price_in, output_per_m=price_out, max_output_tokens=1000, **free)
    budget = RoleBudget(0.10, None)
    router = Router(models={"m": model}, chains={"r": ["m"]}, budgets={"r": budget},
                    pools={"p": KeyPool("p", [("K", "s")])}, transports={"p": provider})

    async def one():
        try:
            await router.complete("r", [{"role": "user", "content": "hi"}])
        except BudgetExhausted:
            return 0
        return 1

    async def play():
        if together:
            return await one() + sum(await asyncio.gather(*(one() for _ in range(99))))
        return sum([await one() for _ in range(100)])

    return asyncio.run(play()), budget.spent


worst = 0.0
for together in (False, True):
    for prices in ((0.0, 0.0), (1.0, 10.0)):
        sent, spent = spend(*prices, together)
        if not together:
            worst = max(worst, spent)
        print(f"{'together' if together else 'in a row'}, prices {prices[0]:g} and {prices[1]:g}: "
              f"{sent} of 100 requests sent, ${spent:.2f} spent on a cap of $0.10")
sys.exit(1 if worst > 0.1500001 else 0)
