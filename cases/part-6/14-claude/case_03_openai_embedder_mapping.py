import asyncio, logging, os, shutil, sys, tempfile, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import *
logging.disable(logging.CRITICAL)

R = types.SimpleNamespace
VEC = {"cats purr": {0: 0.9, 1: 0.1, 2: -0.4}, "tax is due": {0: -0.9, 1: -0.1, 2: 0.4}}   # opposite vectors
class Client:                        # a compatible client that gives each vector as {position: value}
    def __init__(self): self.embeddings = self
    async def create(self, model, input, **kw):
        return R(data=[R(index=i, embedding=VEC[t]) for i, t in enumerate(input)])
class Plain:                         # the same reply from an embedder of one's own
    model_id = "plain@3"
    async def embed(self, texts, kind): return [VEC[t] for t in texts]

async def go(tmp):
    out = {}
    for name, first in (("own embedder", Plain()), ("OpenAIEmbedder", OpenAIEmbedder("m", client=Client()))):
        async with MemoryStore(os.path.join(tmp, name), EmbedderChain([first, HashingEmbedder(64, name="backup")])) as s:
            await s.remember("cats purr")
            d = await s.remember("tax is due")
            out[name] = (d.model_id, d.op, d.distance, (await s.stats())["active"])
    print("expected: a mapping counts as failed, the backup answers, two memories:", out["own embedder"])
    print("got     : with OpenAIEmbedder (stamp, op, distance, active)       :", out["OpenAIEmbedder"])
    return out["own embedder"][0] == "backup@64" and out["OpenAIEmbedder"][:2] == ("m@native", "update")

tmp = tempfile.mkdtemp()
try: bad = asyncio.run(go(tmp))
finally: shutil.rmtree(tmp)
sys.exit(1 if bad else 0)
