"""OpenAIEmbedder turns a mapping or bytes given as a vector into a list, so the chain accepts it and does not fall back."""
import asyncio, logging, math, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def at(d):
    """A unit vector at cosine distance d from [1, 0]."""
    return [1 - d, math.sqrt(1 - (1 - d) ** 2)]


class Table:
    """An embedder that answers from a table."""
    def __init__(self, table, model_id="table@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


async def main(folder):
    from types import SimpleNamespace as NS

    def client(vector):
        async def create(**kw):
            return NS(data=[NS(index=i, embedding=vector) for i, _ in enumerate(kw["input"])])
        return NS(embeddings=NS(create=create))
    bad = False
    for name, vector in (("mapping", {0: .5, 1: .25, 2: .1}), ("bytes", b"\x00\x00\x80?")):
        class Direct:                                   # the same broken answer, not wrapped by OpenAIEmbedder
            model_id = "direct"

            async def embed(self, texts, kind):
                return [vector for _ in texts]
        backup = vm.HashingEmbedder(8, name="backup")
        _, direct = await vm.EmbedderChain([Direct(), backup]).embed(["fact"])
        chain = vm.EmbedderChain([vm.OpenAIEmbedder("m", client=client(vector)), backup])
        async with vm.MemoryStore(os.path.join(folder, name + ".db"), chain) as s:
            d = await s.remember("fact")
            vectors, _ = await chain.embed(["fact"])
        print(f"{name}: any embedder -> {direct}; OpenAIEmbedder -> stored under {d.model_id}, vector {vectors[0][:4]}")
        bad = bad or (direct == "backup@8" and d.model_id != "backup@8")
    print("expected: backup@8 both times (a broken vector counts as a failure)")
    return bad


folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder)) if __import__('inspect').iscoroutinefunction(main) else main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
