"""`circle_king.py link arm` on a link whose allowance cannot be read (a damaged used.json):
prince.arm() WRITES the new grant and only then re-reads the allowance, which raises. The CLI
prints «Not done» and exits 1 — but the grant is on disk, and every retry adds another. `link
status` itself tells the operator that «`link arm` sets a new one»."""
import contextlib, io, json, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tmp = tempfile.mkdtemp(prefix="caso_05_")
rc = 0
try:
    os.environ["CIRCLE_ENV_FILE"] = os.path.join(tmp, "no-such.env")   # no .env read from the cwd
    import circle_king, circle_links, prince
    LINK = "outpost"
    circle_links.declared = lambda: [LINK]                 # collaborators: one declared, active link,
    circle_links.write_root = lambda name: (tmp, "")       # whose root is the temp folder
    folder = os.path.join(tmp, LINK, prince.K2_DIR, prince.ALLOWANCE)

    def run(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = circle_king.cmd_link(list(args))
        return code, out.getvalue().strip()

    def on_disk():
        grants = sorted(n for n in os.listdir(folder) if n.startswith("granted-"))
        return len(grants), sum(json.load(open(os.path.join(folder, n)))["envelopes"] for n in grants)

    print("1) link arm outpost 3        ->", run("arm", LINK, "3"), "| grants on disk:", on_disk())
    with open(os.path.join(folder, "used.json"), "w") as f:
        f.write("{ damaged")                               # the count of the used ones cannot be read
    code, text = run("status")
    print("2) link status               -> exit", code, "|", text)
    before = on_disk()
    code1, text1 = run("arm", LINK, "5")
    after1 = on_disk()
    code2, text2 = run("arm", LINK, "5")
    after2 = on_disk()
    print("expected: `link arm` exits 1 «not done» ONLY IF nothing was armed (or it sets a new, readable"
          " allowance, as `status` says, and exits 0)")
    print(f"got: 3) link arm outpost 5 -> exit {code1} | {text1} | grants on disk {before} -> {after1}")
    print(f"got: 4) the retry          -> exit {code2} | {text2} | grants on disk {after1} -> {after2}")
    with open(os.path.join(folder, "used.json"), "w") as f:
        json.dump({"used": 0}, f)                          # the operator repairs the count by hand
    print("got: once used.json is repaired, the allowance is", prince.allowance(tmp, LINK, create=False),
          "— 3 were armed with exit 0, 10 more with «Not done»")
    if code1 == 1 and "Not done" in text1 and after1 != before:
        rc = 1
finally:
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(rc)
