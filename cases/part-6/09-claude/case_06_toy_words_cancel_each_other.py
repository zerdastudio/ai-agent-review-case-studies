"""Two ordinary words of one text can erase each other in HashingEmbedder: same slot, opposite signs."""
import asyncio
import logging
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from vector_memory import HashingEmbedder, MemoryStore  # noqa: E402

logging.disable(logging.CRITICAL)


async def tell(path, *texts):
    """Remember the texts in a new store; the last decision, or the error."""
    async with MemoryStore(path, HashingEmbedder(), update_distance=0.15, merge_distance=0.60) as store:
        try:
            for text in texts:
                d = await store.remember(text)
            return d.op, d.distance if d.distance is None else round(d.distance, 3)
        except Exception as e:
            return type(e).__name__, str(e)


async def main():
    folder = tempfile.mkdtemp()
    try:
        n = iter(range(100))

        async def case(*texts):
            return await tell(os.path.join(folder, f"{next(n)}.db"), *texts)

        control = await case("Vegan diet menu", "Vegan diet card")
        shared = await case("Vegan allergy menu", "Vegan allergy card")
        print("two of three words shared, control ('vegan diet'):", control)
        print("two of three words shared ('vegan allergy'): expected the same distance; got", shared)

        control2 = await case("Client menu", "Client menu: vegan, diabetes")
        dropped = await case("Client menu", "Client menu: vegan, allergy")
        print("two new words added, control ('vegan, diabetes'):", control2)
        print("two new words added ('vegan, allergy'): expected no update; got", dropped)

        alone = await case("Vegan allergy")
        print("'Vegan allergy' alone: expected add; got", alone)
    finally:
        shutil.rmtree(folder)
    bad = control[1] < 0.5 <= shared[1] or (control2[0] != "update" and dropped[0] == "update") or alone[0] != "add"
    print("DEFECT" if bad else "OK")
    return int(bad)


sys.exit(asyncio.run(main()))
