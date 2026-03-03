"""测试类型分类逻辑"""
import json
from collections import Counter

# 读取测试数据
with open('dataset/test_data.jsonl', 'r', encoding='utf-8') as f:
    data = [json.loads(line) for line in f]

# 统计所有类型
all_types = [d.get('type', 'unknown') for d in data]
type_counts = Counter(all_types)

print("=" * 60)
print("数据集类型统计")
print("=" * 60)

# 分类统计
vs_types = ['normal']
is_types = ['unexist_device', 'unexist_attribute']
vm_types = [t for t in type_counts.keys() if t.startswith('multi') and '_normal' in t]
im_types = [t for t in type_counts.keys() if t.startswith('multi') and ('_unexist_device' in t or '_unexist_attribute' in t)]
mm_types = [t for t in type_counts.keys() if t.startswith('multi') and '_mix' in t]

vs_count = sum(type_counts[t] for t in vs_types)
is_count = sum(type_counts[t] for t in is_types)
vm_count = sum(type_counts[t] for t in vm_types)
im_count = sum(type_counts[t] for t in im_types)
mm_count = sum(type_counts[t] for t in mm_types)

total = len(data)

print(f"\n总样本数: {total}")
print(f"\n【VS (有效单指令)】: {vs_count} ({vs_count/total*100:.1f}%)")
for t in vs_types:
    print(f"  {t}: {type_counts[t]}")

print(f"\n【IS (无效单指令)】: {is_count} ({is_count/total*100:.1f}%)")
for t in is_types:
    print(f"  {t}: {type_counts[t]}")

print(f"\n【VM (有效多指令)】: {vm_count} ({vm_count/total*100:.1f}%)")
for t in sorted(vm_types):
    print(f"  {t}: {type_counts[t]}")

print(f"\n【IM (无效多指令)】: {im_count} ({im_count/total*100:.1f}%)")
for t in sorted(im_types):
    print(f"  {t}: {type_counts[t]}")

print(f"\n【MM (混合多指令)】: {mm_count} ({mm_count/total*100:.1f}%)")
for t in sorted(mm_types):
    print(f"  {t}: {type_counts[t]}")

print(f"\n验证: {vs_count + is_count + vm_count + im_count + mm_count} == {total}")
print("=" * 60)

# 测试分类逻辑
print("\n测试分类逻辑:")
print("-" * 60)

test_types = [
    "normal",
    "unexist_device",
    "unexist_attribute",
    "multi2_normal",
    "multi3_normal",
    "multi2_unexist_device",
    "multi3_unexist_attribute",
    "multi2_mix",
    "multi5_mix",
]

for item_type in test_types:
    is_multi = item_type.startswith("multi")
    
    if not is_multi:
        if item_type == "normal":
            category = "VS"
        elif item_type in ["unexist_device", "unexist_attribute"]:
            category = "IS"
        else:
            category = "Unknown"
    else:
        if "_normal" in item_type:
            category = "VM"
        elif "_mix" in item_type:
            category = "MM"
        elif "_unexist_device" in item_type or "_unexist_attribute" in item_type:
            category = "IM"
        else:
            category = "Unknown"
    
    print(f"{item_type:30} → {category}")

print("=" * 60)
