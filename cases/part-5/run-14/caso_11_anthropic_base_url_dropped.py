import asyncio, shutil, sys, tempfile, types, os
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import load_router

built = []   # what the real AnthropicTransport hands to the SDK client
class AsyncAnthropic:
    def __init__(self, **kw):
        built.append(kw)
        self.messages = self
    async def create(self, **kw):
        return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text="hi")], stop_reason="end_turn",
                                     usage={"input_tokens": 1, "output_tokens": 1})
sys.modules["anthropic"] = types.SimpleNamespace(AsyncAnthropic=AsyncAnthropic)   # stand-in SDK, no network

TOML = """
[providers.gateway]
transport = "anthropic"
base_url = "https://llm-gateway.internal.example"
api_key_env = ["GATEWAY_KEY"]
[models.a]
provider = "gateway"
input_per_m = 1
output_per_m = 1
[roles.r]
chain = ["a"]
budget_usd = 1
"""

async def main(d):
    path = os.path.join(d, "router.toml")
    with open(path, "w") as f:
        f.write(TOML)
    r = load_router(path, env={"GATEWAY_KEY": "gateway-secret"})
    await r.complete("r", [{"role": "user", "content": "x"}])
    url = built[0].get("base_url")
    print("expected: the client is built with the configured base_url, or router.warnings says it was dropped")
    print(f"got: client arguments {sorted(built[0])}, base_url={url!r}, warnings={r.warnings}")
    return 1 if url is None and not r.warnings else 0

d = tempfile.mkdtemp()
try:
    code = asyncio.run(main(d))
finally:
    shutil.rmtree(d)
sys.exit(code)
