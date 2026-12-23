import sys, os
sys.path.insert(0, os.path.abspath("src"))
from llm_router.pricing import usage_from_openai

# an endpoint that lists reasoning_tokens in the details but does NOT include them in completion_tokens:
# total_tokens shows it (100 + 300 + 500 = 900)
u = usage_from_openai({"prompt_tokens": 100, "completion_tokens": 300, "total_tokens": 900,
                       "completion_tokens_details": {"reasoning_tokens": 500}})
billed = u.output + u.reasoning
print("expected: 800 output-side tokens (900 total - 100 prompt), 300 visible + 500 reasoning")
print(f"got: visible={u.output} reasoning={u.reasoning} -> {billed}")
sys.exit(1 if billed < 800 else 0)
