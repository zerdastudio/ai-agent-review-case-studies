"""base_url on an 'anthropic' provider is dropped without a word: the key goes to the SDK's default host."""
import asyncio, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from llm_router import load_router

made = []   # what the SDK client is built with

class AsyncAnthropic:   # stands in for the SDK (no network); the loader and the transport are the real ones
    def __init__(self, **kwargs):
        made.append(kwargs)
        self.messages = self

    async def create(self, **kw):
        return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text="ok")], stop_reason="end_turn",
                                     usage={"input_tokens": 1, "output_tokens": 1})

sys.modules["anthropic"] = types.SimpleNamespace(AsyncAnthropic=AsyncAnthropic)

TOML = """
[providers.gateway]
transport = "anthropic"
base_url = "https://llm-gateway.internal.example"
api_key_env = "GATEWAY_KEY"
[models.a]
provider = "gateway"
input_per_m = 3.0
output_per_m = 15.0
[roles.r]
chain = ["a"]
budget_usd = 1.0
"""

async def main(path):
    try:
        router = load_router(path, env={"GATEWAY_KEY": "gateway-secret"})
    except ValueError as e:
        print("got: refused at build:", e)
        return 0
    await router.complete("r", [{"role": "user", "content": "hi"}])
    print("expected: the client gets base_url='https://llm-gateway.internal.example' (or the router refuses or warns)")
    print("got: client built with", made[0], "| warnings:", router.warnings)
    said = any("base_url" in w for w in router.warnings)
    return 0 if made[0].get("base_url") == "https://llm-gateway.internal.example" or said else 1

tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "r.toml")
    with open(path, "w") as f:
        f.write(TOML)
    code = asyncio.run(main(path))
finally:
    shutil.rmtree(tmp)
sys.exit(code)
