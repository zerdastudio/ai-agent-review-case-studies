"""base_url of an 'anthropic' provider is ignored: the key and the prompt would go to the SDK's default host."""
import asyncio, sys, pathlib, tempfile, shutil, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import load_router

built = []   # what the real AnthropicTransport passes to the SDK client

class AsyncAnthropic:   # stands in for the SDK (no network): records its arguments and answers
    def __init__(self, **kw):
        built.append(kw)
        async def create(**_):
            return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text="ok")],
                                         stop_reason="end_turn", usage={"input_tokens": 1, "output_tokens": 1})
        self.messages = types.SimpleNamespace(create=create)

sys.modules["anthropic"] = types.SimpleNamespace(AsyncAnthropic=AsyncAnthropic)

TOML = """
[providers.gateway]
transport = "anthropic"
base_url = "https://gateway.example.invalid"
api_key_env = "GATEWAY_KEY"
[models.a]
provider = "gateway"
input_per_m = 1
output_per_m = 1
[roles.r]
chain = ["a"]
budget_usd = 1
"""

async def main() -> int:
    folder = pathlib.Path(tempfile.mkdtemp())
    try:
        (folder / "r.toml").write_text(TOML)
        router = load_router(str(folder / "r.toml"), env={"GATEWAY_KEY": "gateway-secret"})
        await router.complete("r", [{"role": "user", "content": "private prompt"}])
    finally:
        shutil.rmtree(folder)
    url = built[0].get("base_url")
    print("expected: the client is built for https://gateway.example.invalid (or the setting is refused/warned)")
    print(f"got: client arguments {sorted(built[0])}, base_url={url!r}, warnings={router.warnings}")
    return 1 if url != "https://gateway.example.invalid" and not router.warnings else 0

sys.exit(asyncio.run(main()))
