"""RoleBudget.add after a window has ended charges the dead window: the cost is wiped at the next look."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from llm_router import BudgetExhausted, RoleBudget

now = [0.0]
budget = RoleBudget(1.0, 100, clock=lambda: now[0])
budget.settle(budget.reserve("r", 0.1), 0.1)
now[0] = 150.0                 # the window has ended: none is running
budget.add(0.9)
print("expected: the $0.90 opens a window (spent 0.90), so a $0.50 call is refused")
try:
    budget.reserve("r", 0.5)
except BudgetExhausted as e:
    print("got: refused:", e)
    sys.exit(0)
print(f"got: $0.50 call accepted; spent={budget.spent}, reserved={budget.reserved}")
sys.exit(1)
