"""OpenAIEmbedder: list(d.embedding) turns bytes or a mapping into numbers before the chain can refuse them."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import struct
from types import SimpleNamespace as NS
from vector_memory import EmbedderChain, HashingEmbedder, MemoryStore, OpenAIEmbedder


class Direct:
    """The same reply without OpenAIEmbedder in between."""
    model_id = "direct@native"
    def __init__(self, value): self.value = value
    async def embed(self, texts, kind): return [self.value for _ in texts]


async def main(folder):
    backup, bad = HashingEmbedder(8), False
    for name, value in (("bytes", struct.pack("<2f", 0.6, 0.8)), ("mapping", {0: 0.5, 7: 0.5})):
        async def create(value=value, **kw):
            return NS(data=[NS(index=i, embedding=value) for i in range(len(kw["input"]))])
        _, direct = await EmbedderChain([Direct(value), backup]).embed(["The client pays late"])
        client = NS(embeddings=NS(create=create))
        chain = EmbedderChain([OpenAIEmbedder("m", client=client), backup])
        async with MemoryStore(os.path.join(folder, name + ".db"), chain) as s:
            d = await s.remember("The client pays late")
        vector = (await chain.embed(["x"]))[0][0]
        print(f"{name}: the chain alone answers with {direct}")
        print(f"  expected: the reply is refused, stored under {backup.model_id}")
        print(f"  got:      stored under {d.model_id}, vector {vector if d.model_id == 'm@native' else '-'}")
        bad |= d.model_id != backup.model_id
    return bad

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
