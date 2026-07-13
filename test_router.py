"""Quick router classification test."""
from router import classify_task

tests = [
    # (prompt_snippet, expected_category)
    ("What is 424 + 686?", "math_reasoning"),
    ("An item costs $71. It has a 30% discount...", "math_reasoning"),
    ("Pipe A can fill a pool in 6 hours...", "math_reasoning"),
    ("Classify the sentiment of this review...", "sentiment_classification"),
    ("Classify the sentiment...watching for sarcasm...", "sentiment_classification"),
    ("Extract all named entities (person, organization, location, date) from...", "named_entity_recognition"),
    ("Extract all named entities...labeling each by type...", "named_entity_recognition"),
    ("Summarize this in one sentence: ...", "text_summarization"),
    ("Summarize this in exactly 2 bullet points, each under 15 words: ...", "text_summarization"),
    ("What is photosynthesis? Explain in one or two sentences.", "factual_knowledge"),
    ("Explain photosynthesis in under 40 words, then give one concrete example.", "factual_knowledge"),
    ("Three friends, Ana, Ben, and Cleo, each own a different pet: a cat, a dog, or a fish...", "logical_reasoning"),
    ("Five houses in a row are painted different colors...", "logical_reasoning"),
    ("Find and explain the bug in this Python function:\n```python\ndef is_even(n):\n    pass\n```", "code_debugging"),
    ("Write a Python function `is_palindrome(s)` that...", "code_generation"),
    ("Explain the difference between concurrency and parallelism in under 35 words...", "factual_knowledge"),
    ("You invest $1000. In year 1 it grows by 5%...", "math_reasoning"),
    ("A tank starts with 480 liters. It drains at 8 liters per minute...", "math_reasoning"),
]

all_pass = True
for prompt, expected_cat in tests:
    cat, diff, target = classify_task(prompt)
    status = "PASS" if cat == expected_cat else "FAIL"
    if status == "FAIL":
        all_pass = False
    print(f"  {status}: cat={cat:<30s} expected={expected_cat:<30s} diff={diff:<5s} target={target}")

print(f"\n{'ALL TESTS PASSED' if all_pass else 'SOME TESTS FAILED'}")
