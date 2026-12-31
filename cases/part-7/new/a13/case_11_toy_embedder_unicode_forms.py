"""HashingEmbedder: the same word, composed (NFC) or decomposed (NFD), counts as two different words."""
import asyncio, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import unicodedata
from vector_memory import HashingEmbedder, MemoryStore


async def main(folder):
    nfc = unicodedata.normalize("NFC", "Zoë Müller prefers café")
    nfd = unicodedata.normalize("NFD", nfc)
    async with MemoryStore(os.path.join(folder, "m.db"), HashingEmbedder()) as s:
        await s.remember(nfc)
        d = await s.remember(nfd)
        active = (await s.stats())["active"]
    print("both texts read:", nfc, "| canonically equal:", unicodedata.normalize("NFC", nfd) == nfc)
    print("expected: update, distance 0.000, 1 memory")
    print(f"got:      {d.op}, distance {d.distance:.3f}, {active} memories")
    return d.op != "update"

folder = tempfile.mkdtemp()
try:
    bad = asyncio.run(main(folder))
finally:
    shutil.rmtree(folder, ignore_errors=True)
print("DEFECT" if bad else "OK")
sys.exit(1 if bad else 0)
