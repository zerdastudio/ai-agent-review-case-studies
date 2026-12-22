"""Two envelopes refused BEFORE the signal (a kind with no route): both receipts are released, and
_open_for says «the Tower carries its name». With two published names that share their first 64
characters, the Tower slug `inbound-<link>-<name>` is cut at 80 characters by CircleTower: ONE entry,
the second overwrites the first, and the first name is in the Tower no more."""
import asyncio, json, os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
import prince
from circle_tower import CircleTower

tmp = tempfile.mkdtemp()
try:
    root, link = os.path.join(tmp, "links"), "outpost"
    box = os.path.join(root, link, "to_k2")
    os.makedirs(box)
    prefix = "report-" + "x" * 70
    names = [prefix + "-first.json", prefix + "-second.json"]
    for n in names:
        with open(os.path.join(box, n), "w") as f:
            json.dump({"kind": "no_such_kind", "payload": {"report": "r"}}, f)
    envelopes, refusals = prince._read_slot(root, link, None, 10)
    assert len(envelopes) == 2 and not refusals, (envelopes, refusals)
    tower_dir = os.path.join(tmp, "tower")
    p = prince.Prince(tower=CircleTower(tower_dir=tower_dir))

    async def run():
        for e in envelopes:
            await p._open_for(link, e, {}, root, False)
    asyncio.run(run())

    released = sorted(os.listdir(os.path.join(root, link, "k2", "done")))
    entries = []
    cat = os.path.join(tower_dir, prince.INBOUND_CATEGORY)
    for d in sorted(os.listdir(cat)):
        with open(os.path.join(cat, d, "failure.json")) as f:
            entries.append(json.load(f))
    named = {e["detail"].get("file") for e in entries}
    print(f"receipts released: {len(released)}")
    print(f"expected: 2 Tower entries naming {names}")
    print(f"got: {len(entries)} entr(y/ies), names {sorted(named)}, counts {[e['count'] for e in entries]}")
    defect = len(released) == 2 and not set(names) <= named
    print("DEFECT: a released envelope's name is not in the Tower" if defect else "no defect")
    sys.exit(1 if defect else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
