import asyncio, os, shutil, sqlite3, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import logging; logging.disable(logging.CRITICAL)
import vector_memory as vm


class Table:
    """An embedder of our own: a table of vectors."""
    def __init__(self, table, model_id="t@2"):
        self.table, self.model_id = table, model_id

    async def embed(self, texts, kind):
        return [self.table[t] for t in texts]


def at(d):
    c = 1.0 - d
    return [c, (1.0 - c * c) ** 0.5]


def finish(main):
    tmp = tempfile.mkdtemp()
    try:
        bad = main(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("DEFECT" if bad else "ok")
    sys.exit(1 if bad else 0)


def main(tmp):
    from vector_memory import calibrate as _  # noqa
    from vector_memory.calibrate import main as cli
    path = os.path.join(tmp, "pairs.toml")
    with open(path, "w") as f:
        f.write('unrelated = [["a", "b"]]\nparaphrases = ' + "[" * 20000 + "]" * 20000 + "\n")
    os.environ["CASE_KEY"] = "x"
    print("expected: exit code 2 and 'cannot use ...' (a malformed pairs file)")
    try:
        code = cli([path, "--key-env", "CASE_KEY"])
    except RecursionError as e:
        print("got     : RecursionError out of main(), that is a traceback and exit code 1:", str(e)[:80])
        return True
    print("got     :", code)
    return code != 2


finish(main)
