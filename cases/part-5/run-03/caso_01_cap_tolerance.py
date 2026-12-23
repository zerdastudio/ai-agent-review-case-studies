"""RoleBudget.reserve lets a call through whose worst case is above what is left: the cap is passed."""
import os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
sys.dont_write_bytecode = True
from llm_router import RoleBudget, BudgetExhausted

tmp = tempfile.mkdtemp()
try:
    b = RoleBudget(1.0, 3600.0)
    amount = 1.0 + 5e-10          # a worst case 0.5 billionth above the whole cap
    try:
        r = b.reserve("r", amount)
        b.settle(r, amount)       # the call costs exactly its worst case
        passed = True
    except BudgetExhausted:
        passed = False
    print("expected: BudgetExhausted (spent + reserved + worst case must be <= cap, docstring of RoleBudget)")
    print(f"got: reserved ok={passed}, spent={b.spent!r} cap={b.cap!r} spent>cap={b.spent > b.cap}")
    sys.exit(1 if b.spent > b.cap else 0)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
