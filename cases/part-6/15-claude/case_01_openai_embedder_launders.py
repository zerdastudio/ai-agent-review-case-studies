import asyncio, array, logging, os, shutil, sys, tempfile
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm

RAW = array.array("f", [0.6, 0.8]).tobytes()
REPLIES = {"a mapping": {0: 0.6, 1: 0.8}, "a set": {0.8, 0.6}, "raw bytes": RAW}


class Client:                       # the stand-in client that OpenAIEmbedder(client=...) takes
    def __init__(self, embedding):
        async def create(model, input, **extra):
            return NS(data=[NS(index=i, embedding=embedding) for i in range(len(input))])
        self.embeddings = NS(create=create)


class Own:                          # the same reply from an embedder of our own: the control
    model_id = "own@2"
    def __init__(self, embedding): self.embedding = embedding
    async def embed(self, texts, kind): return [self.embedding for _ in texts]


async def go(tmp):
    bad = False
    for i, (name, reply) in enumerate(REPLIES.items()):
        for label, first in (("own embedder (control)", Own(reply)),
                             ("OpenAIEmbedder", vm.OpenAIEmbedder("m", client=Client(reply)))):
            chain = vm.EmbedderChain([first, vm.HashingEmbedder(name="backup")])
            async with vm.MemoryStore(os.path.join(tmp, f"{i}{label[:3]}.db"), chain) as s:
                await s.remember("the client pays in 30 days")
                vector, stamp = (await chain.embed(["the client pays in 30 days"]))
                got = (await s.get(1))["model_id"]
            print(f"{name}, {label}: expected stamp backup@256; got {got}", "" if got == "backup@256" else vector[0])
            bad |= got != "backup@256"
    return bad


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
