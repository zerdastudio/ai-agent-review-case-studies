"""caso_40: the Prince files its Tower entries under slug `inbound-<link>-<what>`; `what` is K2_DIR ("k2") for
three different reasons (slot_full, slot_not_measured, private_unavailable) and "queue" for three others
(queue_full, garrison_state_not_saved, garrison_state_not_loaded). The Tower merges by slug and OVERWRITES
reason and detail, so the earlier reason is gone from the archive: an entry the plancia promises is lost."""
import os, sys, shutil, tempfile, asyncio, json
sys.path.insert(0, os.getcwd())
import prince
from circle_tower import CircleTower

tmp = tempfile.mkdtemp(prefix="caso40_")
try:
    tower = CircleTower(tower_dir=os.path.join(tmp, "tower"))
    p = prince.Prince(tower=tower)
    root = os.path.join(tmp, "root"); os.makedirs(root)
    census = {n: {"files": 20000, "bytes": 1} for n in (prince.RECEIVED, prince.DONE, prince.REFUSED)}

    async def go():
        # 1. the slot is full (the real method says it, once)
        await p._slot_full("outpost", root, census)
        # 2. later the slot cannot be measured (what _relay_inbound_link says in that case)
        await p._say_once("outpost", prince.K2_DIR, "slot_not_measured", {"why": "EIO: nothing is taken"})
    asyncio.run(go())

    found = []
    base = os.path.join(tmp, "tower", prince.INBOUND_CATEGORY)
    for d in sorted(os.listdir(base)):
        doc = json.load(open(os.path.join(base, d, "failure.json")))
        found.append((d, doc["reason"], doc["count"]))
    reasons = {r for _, r, _ in found}
    print("expected: the Tower holds BOTH 'slot_full' and 'slot_not_measured' (the plancia lists each as an entry)")
    print("got:", found)
    sys.exit(1 if "slot_full" not in reasons else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
