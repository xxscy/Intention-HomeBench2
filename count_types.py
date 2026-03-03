import json
from collections import Counter

# Read the JSONL file (one JSON object per line)
data = []
with open('code/results/ablation_full_framework.json', 'r', encoding='utf-8') as f:
    for line in f:
        if line.strip():
            data.append(json.loads(line))

# Count types
type_counter = Counter()
for item in data:
    item_type = item.get('type', 'unknown')
    type_counter[item_type] += 1

# Print results
print(f"Total samples: {len(data)}")
print(f"\nUnique types: {len(type_counter)}")
print("\nType distribution:")
for type_name, count in sorted(type_counter.items()):
    print(f"  {type_name}: {count}")
