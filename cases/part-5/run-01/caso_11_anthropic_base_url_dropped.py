import sys, os, asyncio, tempfile, shutil, types
sys.path.insert(0, os.path.abspath("src"))
from llm_router import load_router

# a stand-in for the `anthropic` SDK (offline): it only notes where the client was pointed
made = []
class Messages:
    async def create(self, **kw):
        block = types.SimpleNamespace(type="text", text="hello")
        return types.SimpleNamespace(content=[block], stop_reason="end_turn",
                                     usage={"input_tokens": 1, "output_tokens": 1})
class AsyncAnthropic:
    def __init__(self, **kw):
        made.append(kw); self.messages = Messages()
sys.modules["anthropic"] = types.SimpleNamespace(AsyncAnthropic=AsyncAnthropic)

TOML = """
[providers.gateway]
transport = "anthropic"
base_url = "https://llm-gateway.internal.example"
api_key_env = ["GATEWAY_KEY"]
[models.a]
provider = "gateway"
model = "m"
input_per_m = 1.0
output_per_m = 1.0
[roles.r]
chain = ["a"]
budget_usd = 1.0
"""

async def main(d):
    path = os.path.join(d, "router.toml")
    with open(path, "w") as f: f.write(TOML)
    router = load_router(path, env={"GATEWAY_KEY": "gateway-secret"})
    await router.complete("r", [{"role": "user", "content": "hi"}])
    url = made[0].get("base_url")
    warned = any("base_url" in w for w in router.warnings)
    print("expected: the client is pointed at the configured base_url (or the router refuses or warns)")
    print(f"got: client base_url={url!r} (None = the SDK's default, api.anthropic.com) warnings={router.warnings}")
    return 1 if url is None and not warned else 0

d = tempfile.mkdtemp()
try: code = asyncio.run(main(d))
finally: shutil.rmtree(d)
sys.exit(code)
