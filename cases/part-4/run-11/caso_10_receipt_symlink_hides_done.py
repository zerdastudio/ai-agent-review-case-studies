"""caso_10: _read_receipt must not let a received/ that cannot be entered hide a receipt held in done/.
received/ is a symlink -> MailboxOutsideRoot (not an OSError) escapes the loop; done/ is never looked at."""
import os, sys, shutil, tempfile, json
sys.path.insert(0, os.getcwd())
import prince

tmp = tempfile.mkdtemp(prefix="caso10_")
try:
    root, link = os.path.join(tmp, "root"), "outpost"
    os.makedirs(root)
    with prince._inside(root, link, prince.DONE, prince.RECEIVED, create=True) as (private, f):
        pass
    k2 = os.path.join(root, link, prince.K2_DIR)
    name = "0-abcd1234-r.json"
    with open(os.path.join(k2, prince.DONE, name), "w") as fh:
        json.dump({"kind": "report", "payload": {"report": "R"}}, fh)
    os.rmdir(os.path.join(k2, prince.RECEIVED))
    os.makedirs(os.path.join(tmp, "elsewhere"))
    os.symlink(os.path.join(tmp, "elsewhere"), os.path.join(k2, prince.RECEIVED))
    print("expected: the receipt is read from done/ (a received/ that cannot be entered must not hide done/)")
    try:
        got = prince._read_receipt(root, link, name)
        print("got: read", got); sys.exit(0)
    except Exception as e:
        print(f"got: {type(e).__name__}: {e}")
        sys.exit(1)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
