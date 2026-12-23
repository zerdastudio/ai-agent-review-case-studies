import asyncio, os, sys, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
from llm_router import ChainExhausted, build_router

built = []
class Client:                       # stands in for the anthropic SDK: records where the key would be sent
    def __init__(self, **kw):
        built.append(kw)
        self.messages = self
    async def create(self, **kw):
        raise RuntimeError("offline")
sys.modules["anthropic"] = types.SimpleNamespace(AsyncAnthropic=Client)

URL = "https://gateway.example.invalid"
conf = {"providers": {"gw": {"transport": "anthropic", "base_url": URL, "api_key_env": "GATEWAY_KEY"}},
        "models": {"a": {"provider": "gw", "input_per_m": 1, "output_per_m": 1}},
        "roles": {"r": {"chain": ["a"], "budget_usd": 1}}}

async def main():
    router = build_router(conf, env={"GATEWAY_KEY": "secret-of-the-gateway"})
    try:
        await router.complete("r", [{"role": "user", "content": "hi"}])
    except ChainExhausted:
        pass
    url = built[0].get("base_url")
    print(f"expected: the client is built for {URL}, or router.warnings says base_url is dropped")
    print(f"got: client base_url={url!r} (the SDK's default host); warnings {router.warnings}")
    return url != URL and not any("base_url" in w for w in router.warnings)

sys.exit(1 if asyncio.run(main()) else 0)
