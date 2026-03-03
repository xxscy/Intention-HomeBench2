import json

# 读取两个结果文件
def load_jsonl(filepath):
    data = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line))
    return data

# 加载数据
qwen_ia_test = load_jsonl('code/results/qwen_ia_test_result.json')
ablation_full = load_jsonl('code/results/ablation_full_framework.json')

print("=" * 80)
print("数据集对比\n")
print(f"qwen_ia_test_result.json: {len(qwen_ia_test)} 条")
print(f"ablation_full_framework.json: {len(ablation_full)} 条")

# 筛选MM类型
def get_mm_samples(data):
    mm = []
    for item in data:
        item_type = item.get('type', '')
        if item_type.startswith("multi") and ("_mix" in item_type or "_unexist_" in item_type):
            if "_normal" not in item_type:
                mm.append(item)
    return mm

qwen_mm = get_mm_samples(qwen_ia_test)
ablation_mm = get_mm_samples(ablation_full)

print(f"\nMM类型样本数:")
print(f"qwen_ia_test: {len(qwen_mm)}")
print(f"ablation_full: {len(ablation_mm)}")

# 对比第一个样本
print("\n" + "=" * 80)
print("第一个MM样本对比 (home97_multi_277):\n")

qwen_sample = [s for s in qwen_mm if s['id'] == 'home97_multi_277'][0]
ablation_sample = [s for s in ablation_mm if s['id'] == 'home97_multi_277'][0]

print("qwen_ia_test_result.json:")
print(f"  Generated: {qwen_sample['generated'][:150]}...")
print(f"  Expected: {qwen_sample['expected'][:150]}...")
print(f"  IA Status: {qwen_sample.get('ia_status', 'N/A')}")
print(f"  Grounding: {qwen_sample.get('grounding', 'N/A')}")

print("\nablation_full_framework.json:")
print(f"  Generated: {ablation_sample['generated'][:150]}...")
print(f"  Expected: {ablation_sample['expected'][:150]}...")
print(f"  IA Status: {ablation_sample.get('ia_status', 'N/A')}")
print(f"  Grounding: {ablation_sample.get('grounding', 'N/A')}")

# 统计generated格式
print("\n" + "=" * 80)
print("Generated格式对比:\n")

def count_generated_patterns(samples):
    patterns = {
        'single_error': 0,
        'multiple_ops': 0
    }
    for item in samples:
        gen = item['generated']
        if gen == "{error_input}":
            patterns['single_error'] += 1
        else:
            patterns['multiple_ops'] += 1
    return patterns

qwen_patterns = count_generated_patterns(qwen_mm)
ablation_patterns = count_generated_patterns(ablation_mm)

print("qwen_ia_test_result.json:")
print(f"  单个error_input: {qwen_patterns['single_error']} ({qwen_patterns['single_error']/len(qwen_mm)*100:.1f}%)")
print(f"  多个操作: {qwen_patterns['multiple_ops']} ({qwen_patterns['multiple_ops']/len(qwen_mm)*100:.1f}%)")

print("\nablation_full_framework.json:")
print(f"  单个error_input: {ablation_patterns['single_error']} ({ablation_patterns['single_error']/len(ablation_mm)*100:.1f}%)")
print(f"  多个操作: {ablation_patterns['multiple_ops']} ({ablation_patterns['multiple_ops']/len(ablation_mm)*100:.1f}%)")

# 统计IA状态
print("\n" + "=" * 80)
print("IA Status对比:\n")

def count_ia_status(samples):
    status_count = {}
    for item in samples:
        status = item.get('ia_status', 'Unknown')
        status_count[status] = status_count.get(status, 0) + 1
    return status_count

qwen_ia = count_ia_status(qwen_mm)
ablation_ia = count_ia_status(ablation_mm)

print("qwen_ia_test_result.json:")
for status, count in sorted(qwen_ia.items(), key=lambda x: x[1], reverse=True):
    print(f"  {status}: {count} ({count/len(qwen_mm)*100:.1f}%)")

print("\nablation_full_framework.json:")
for status, count in sorted(ablation_ia.items(), key=lambda x: x[1], reverse=True):
    print(f"  {status}: {count} ({count/len(ablation_mm)*100:.1f}%)")

# 关键发现
print("\n" + "=" * 80)
print("关键差异:\n")
print(f"1. 数据集大小: qwen有{len(qwen_ia_test)}条，ablation有{len(ablation_full)}条")
print(f"2. MM样本数: qwen有{len(qwen_mm)}条，ablation有{len(ablation_mm)}条")
print(f"3. 多操作输出: qwen有{qwen_patterns['multiple_ops']}条({qwen_patterns['multiple_ops']/len(qwen_mm)*100:.1f}%)，ablation有{ablation_patterns['multiple_ops']}条({ablation_patterns['multiple_ops']/len(ablation_mm)*100:.1f}%)")
print(f"4. IA Status字段: qwen使用'{list(qwen_ia.keys())[0]}'等，ablation使用'{list(ablation_ia.keys())[0]}'等")
