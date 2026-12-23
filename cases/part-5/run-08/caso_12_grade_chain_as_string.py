import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import FakeTransport, Response, Usage, build_router

conf = {"providers": {"p": {"api_key_env": "KEY"}},           # api_key_env may be written as a plain string
        "models": {k: {"provider": "p", "input_per_m": 1, "output_per_m": 1} for k in ("strong", "cheap")},
        "roles": {"review": {"premium": "strong", "standard": ["cheap"], "budget_usd": 1}}}   # no brackets

async def main():
    t = FakeTransport({k: [Response(k, Usage(1, 1))] for k in ("strong", "cheap")})
    try:
        router = build_router(conf, env={"KEY": "x"}, transports={"p": t})
    except ValueError as e:
        print("refused at build:", e)
        return False
    res = await router.complete("review", [{"role": "user", "content": "hi"}], grade="premium")
    print("expected: the build refuses a chain that is not a list (or premium is served by 'strong')")
    print(f"got: built; a premium call was answered by {res.key!r}, grade {res.grade!r}")
    for w in router.warnings:
        print("  warning:", w)
    return res.key != "strong"

sys.exit(1 if asyncio.run(main()) else 0)
