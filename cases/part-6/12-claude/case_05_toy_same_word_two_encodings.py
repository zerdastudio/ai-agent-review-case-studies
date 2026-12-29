"""The same accented word, composed or decomposed, is two unrelated words for the toy embedder and reranker."""
import asyncio, logging, os, shutil, sys, tempfile, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import vector_memory as vm
logging.disable(logging.CRITICAL)


def main(folder):
    import unicodedata
    a = "caf\u00e9"
    b = unicodedata.normalize("NFD", a)

    async def go():
        async with vm.MemoryStore(os.path.join(folder, "m.db"), vm.HashingEmbedder()) as s:
            await s.remember(a)
            return await s.remember(b), await vm.OverlapReranker().rerank(a, [b])
    d, share = asyncio.run(go())
    print("expected: update at distance 0, and a share of 1.0 (the same word)")
    print(f"got: {d.op} at distance {d.distance}, share {share[0]}")
    return d.op == "add" and share == [0.0]


folder = tempfile.mkdtemp()
try:
    bad = main(folder)
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(1 if bad else 0)
