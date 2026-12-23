import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from llm_router import BudgetExhausted, RoleBudget

now = [0.0]
b = RoleBudget(1.0, 3600, clock=lambda: now[0])
b.settle(b.reserve("r", 0.5), 0.5)
now[0] = 4000                        # that window has ended; nothing is running
try:
    b.reserve("r", 1.5)              # one call too big for the cap
    sys.exit(0)
except BudgetExhausted as e:
    print("expected: an error that does not claim a 3600 s window never resets (a smaller call fits right now)")
    print("got:", e)
    bug = "resets never" in str(e)
b.reserve("r", 0.9)
print("a $0.90 call is accepted right after")
sys.exit(1 if bug else 0)
