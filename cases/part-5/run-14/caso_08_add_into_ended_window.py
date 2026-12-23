import sys
sys.path.insert(0, "src")
sys.dont_write_bytecode = True
from llm_router import BudgetExhausted, RoleBudget

now = [0.0]
b = RoleBudget(1.0, 100, clock=lambda: now[0])
b.settle(b.reserve("r", 0.1), 0.1)   # a window opens at t=0
now[0] = 150.0                       # it has ended; nothing has read the budget since
b.add(0.9)                           # a cost charged while no window is running
print("expected: the $0.90 opens a new window and stays in it; another $0.90 is refused under a $1.00 cap")
print(f"got: on the next read: resets_in={b.resets_in()}, spent=${b.spent:.2f}")
try:
    b.reserve("r", 0.9)
except BudgetExhausted as e:
    print("     refused:", e)
    sys.exit(0)
print("     a second $0.90 was accepted at the same instant: $1.80 on a $1.00 cap")
sys.exit(1)
