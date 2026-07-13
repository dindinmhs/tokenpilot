"""Test router against all queries in queries_raw.json."""
import json
from router import classify_task

with open("queries_raw.json") as f:
    tasks = json.load(f)

total = len(tasks)
correct = 0
mismatches = []

# Category name mapping (queries_raw uses slightly different names)
cat_map = {
    "math_reasoning": "math_reasoning",
    "sentiment_classification": "sentiment_classification",
    "named_entity_recognition": "named_entity_recognition",
    "factual_knowledge": "factual_knowledge",
    "text_summarization": "text_summarization",
    "logical_reasoning": "logical_reasoning",
    "code_debugging": "code_debugging",
    "code_generation": "code_generation",
}

stats = {"deterministic": 0, "local": 0, "api": 0}

for task in tasks:
    expected_cat = task["category"]
    prompt = task["prompt"]
    task_id = task["id"]

    cat, diff, target = classify_task(prompt)
    stats[target] += 1

    if cat == expected_cat:
        correct += 1
    else:
        mismatches.append(f"  {task_id}: got={cat}, expected={expected_cat}")

print(f"Classification accuracy: {correct}/{total} ({correct/total*100:.1f}%)")
print(f"\nRouting breakdown:")
print(f"  Deterministic: {stats['deterministic']} tasks (0 tokens)")
print(f"  Local:         {stats['local']} tasks (0 tokens)")
print(f"  API:           {stats['api']} tasks (costs tokens)")
print(f"  Total:         {total} tasks")
print(f"  Token-free:    {stats['deterministic']+stats['local']}/{total} ({(stats['deterministic']+stats['local'])/total*100:.1f}%)")

if mismatches:
    print(f"\nMismatches ({len(mismatches)}):")
    for m in mismatches:
        print(m)
else:
    print("\nAll classifications correct!")
