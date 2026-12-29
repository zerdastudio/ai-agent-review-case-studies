import asyncio, logging, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
logging.disable(logging.CRITICAL)
import vector_memory as vm

OLD, NEW = "client pays invoices within thirty days", "client pays invoices within thirty days by bank transfer"


class During:
    def __init__(self, *acts): self.acts = acts
    async def rerank(self, query, documents):
        for act in self.acts:
            await act()
        return [1.0] * len(documents)


async def merger(old, new): return new


async def recall(tmp, name, merge, move):
    async with vm.MemoryStore(os.path.join(tmp, name), vm.HashingEmbedder(), update_distance=0.01,
                              merge_distance=0.6, merger=merger) as s:
        await s.remember(OLD)
        ops = []

        async def do_merge(): d = await s.remember(NEW); ops.append((d.op, d.model_id))
        async def do_move(): await s.reembed(vm.HashingEmbedder(512, name="new"))
        hits = await s.recall(OLD, reranker=During(*[do_merge] * merge, *[do_move] * move))
        print(f"{name}: merge {ops}, now {(await s.get(1))['model_id']}; recall ->", [h.text for h in hits])
        return [h.text for h in hits]


async def go(tmp):
    a = await recall(tmp, "merge only (control)", 1, 0)
    b = await recall(tmp, "reembed only (control)", 0, 1)
    c = await recall(tmp, "merge, then reembed", 1, 1)
    print("expected in the last one:", [NEW], "(the merge did not move it)")
    return a == [NEW] and b == [OLD] and c != [NEW]


tmp = tempfile.mkdtemp()
try:
    bad = asyncio.run(go(tmp))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("DEFECT" if bad else "ok")
sys.exit(bad)
